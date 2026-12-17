"""媒体库通知 V3 结构化卡片：字段映射、进度条、宿主富通知与纯文本回退。"""

from unittest.mock import Mock

from app.plugins.mediaservernotifypro import MediaServerNotifyPro
from app.plugins.mediaservernotifypro.core import (
    FIELD_CONFIG_VERSION,
    MAX_FIELD_VALUE_CHARS,
    MAX_OVERVIEW_CHARS,
    MAX_PLAIN_TEXT_CHARS,
    FieldTemplateRenderer,
    clamp_text,
    default_field_configs,
    format_progress_bar,
    migrate_field_configs,
    render_card_html,
)
from app.schemas.types import MessageType
from app.sdk.notification import (
    NotificationBlock,
    NotificationContent,
    NotificationField,
    NotificationLink,
)


def _sample():
    return {
        "channel": "emby",
        "server": "家庭媒体库",
        "title": "兰香如故",
        "display_name": "兰香如故 (2026)",
        "year": "2026",
        "season_episode": "S01E21 - 示例集",
        "rating": "9.4/10",
        "region": "中国大陆",
        "actors": "演员甲、演员乙",
        "overview": "一段剧情简介。",
        "user": "测试用户",
        "device": "Apple TV · VidHub",
        "client": "VidHub",
        "ip": "192.0.2.1 中国 上海",
        "progress": "72.4%",
        "time": "2026-12-17 08:30:00",
        "library": "电视剧库",
        "file_count": "1",
        "tmdb_url": "https://www.themoviedb.org/tv/123",
        "_image": "https://image.tmdb.org/t/p/w500/poster.jpg",
        "_link": "https://www.themoviedb.org/tv/123",
    }


def _plugin() -> MediaServerNotifyPro:
    plugin = object.__new__(MediaServerNotifyPro)
    plugin._initialize_core()
    return plugin


def test_library_added_card_uses_structured_fields_blocks_and_link():
    card = FieldTemplateRenderer(default_field_configs()).render_card("library_added", _sample())
    assert card["title"] == "📂 已入库 1 个文件\n兰香如故 (2026)"
    assert [row["label"] for row in card["fields"]] == [
        "📺 季集",
        "🗂️ 媒体库分类",
        "⭐ 评分",
        "🏳️ 地区",
        "🎬 演员",
        "🖥️ 服务器",
        "🕐 时间",
    ]
    widths = {row["label"]: row["full_width"] for row in card["fields"]}
    assert widths["📺 季集"] is True
    assert widths["🗂️ 媒体库分类"] is False
    assert widths["⭐ 评分"] is False
    assert widths["🏳️ 地区"] is False
    assert widths["🎬 演员"] is True
    assert widths["🖥️ 服务器"] is False
    assert widths["🕐 时间"] is True
    assert card["blocks"] == [
        {"title": "📖 剧情简介", "text": "一段剧情简介。", "collapsed": True}
    ]
    assert card["links"] == [{"label": "TMDB 详情", "url": "https://www.themoviedb.org/tv/123"}]
    assert card["footer"] == "媒体库通知 Pro"


def test_playback_cards_include_rich_metadata_by_default():
    configs = default_field_configs()
    for action in ("playback_started", "playback_stopped", "playback_paused", "playback_resumed"):
        enabled = {row["key"] for row in configs[action] if row["enabled"]}
        assert {"overview", "rating", "region", "actors"} <= enabled
        assert "library" not in enabled
    rated = {row["key"] for row in configs["rated"] if row["enabled"]}
    assert {"overview", "rating", "region", "actors"} <= rated

    for row in configs["playback_stopped"]:
        if row["key"] == "progress":
            row["label"] = "观看进度"
        if row["key"] == "device":
            row["enabled"] = False
    card = FieldTemplateRenderer(configs).render_card("playback_stopped", _sample())
    fields = {row["label"]: row for row in card["fields"]}
    assert fields["⏱️ 观看进度"]["value"] == "▰▰▰▰▰▰▰▱▱▱ 72.4%"
    assert fields["⭐ 评分"]["value"] == "9.4/10"
    assert fields["🏳️ 地区"]["value"] == "中国大陆"
    assert fields["🎬 演员"]["value"] == "演员甲、演员乙"
    assert "📱 设备" not in fields
    assert [block["title"] for block in card["blocks"]] == ["📖 剧情简介"]
    assert card["blocks"][0]["collapsed"] is True


def test_auth_and_test_cards_do_not_expose_tmdb_links():
    renderer = FieldTemplateRenderer(default_field_configs())
    for action in ("auth_success", "auth_failed", "test"):
        card = renderer.render_card(action, _sample())
        assert card["links"] == []
        assert "\n" not in card["title"]


def test_long_overview_and_values_fit_telegram_limits():
    sample = dict(_sample(), overview="剧" * 5000, actors="演" * 500)
    renderer = FieldTemplateRenderer(default_field_configs())
    card = renderer.render_card("playback_started", sample)
    block = next(item for item in card["blocks"] if item["title"] == "📖 剧情简介")
    assert block["text"] == "剧" * (MAX_OVERVIEW_CHARS - 1) + "…"
    actor = next(item for item in card["fields"] if item["label"] == "🎬 演员")
    assert actor["value"] == "演" * (MAX_FIELD_VALUE_CHARS - 1) + "…"
    html_source = render_card_html(card, "https://image.tmdb.org/t/p/w500/poster.jpg")
    assert len(html_source.encode("utf-8")) < 32768
    _, body = renderer.render("playback_started", sample)
    assert "剧" * (MAX_OVERVIEW_CHARS - 1) + "…" in body
    assert len(body) <= MAX_PLAIN_TEXT_CHARS < 4096
    assert clamp_text(" a\n\n b\tc ", 10) == "a b c"


def test_legacy_configs_enable_new_overview_fields_once():
    configs = default_field_configs()
    for action in ("library_added", "library_deleted", "playback_started", "playback_stopped", "rated"):
        for row in configs[action]:
            if row["key"] in {"overview", "rating", "region", "actors", "library"}:
                row["enabled"] = False
    migrated, outdated = migrate_field_configs(configs, None)
    assert outdated is True
    for action in ("playback_started", "playback_stopped", "rated"):
        enabled = {row["key"] for row in migrated[action] if row["enabled"]}
        assert {"overview", "rating", "region", "actors"} <= enabled
    deleted = {row["key"] for row in migrated["library_deleted"] if row["enabled"]}
    assert {"overview", "rating"} <= deleted
    added = {row["key"] for row in migrated["library_added"] if row["enabled"]}
    assert {"library", "overview", "rating", "region", "actors"} <= added

    for row in migrated["playback_started"]:
        if row["key"] == "overview":
            row["enabled"] = False
    stable, outdated_again = migrate_field_configs(migrated, FIELD_CONFIG_VERSION)
    assert outdated_again is False
    assert next(
        row for row in stable["playback_started"] if row["key"] == "overview"
    )["enabled"] is False


def test_init_plugin_persists_migrated_config_version():
    plugin = _plugin()
    plugin._refresh_library_records = lambda: None
    plugin.update_config = Mock()
    legacy_configs = default_field_configs()
    for action in ("playback_started", "playback_stopped", "rated"):
        for row in legacy_configs[action]:
            if row["key"] in {"overview", "rating", "region", "actors"}:
                row["enabled"] = False
    plugin.init_plugin({
        "enabled": True,
        "types": ["playback_started"],
        "mediaservers": [],
        "field_configs": legacy_configs,
    })
    saved = plugin.update_config.call_args.args[0]
    assert saved["field_config_version"] == FIELD_CONFIG_VERSION
    rows = {row["key"]: row for row in saved["field_configs"]["playback_started"]}
    assert rows["overview"]["enabled"] is True
    assert rows["rating"]["enabled"] is True
    assert plugin._enabled is True


def test_progress_bar_clamps_and_preserves_unparseable_values():
    assert format_progress_bar("0%") == "▱▱▱▱▱▱▱▱▱▱ 0%"
    assert format_progress_bar("100%") == "▰▰▰▰▰▰▰▰▰▰ 100%"
    assert format_progress_bar("36%") == "▰▰▰▰▱▱▱▱▱▱ 36%"
    assert format_progress_bar("abc") == "abc"


def test_v3_builds_host_notification_content_and_posts_rich_message():
    plugin = _plugin()
    content = plugin._build_rich_content("playback_stopped", _sample())
    assert isinstance(content, NotificationContent)
    assert content.title == "⏹️ 停止播放\n兰香如故 (2026)"
    assert all(isinstance(field, NotificationField) for field in content.fields)
    assert all(isinstance(block, NotificationBlock) for block in content.blocks)
    assert content.links == [NotificationLink(label="TMDB 详情", url="https://www.themoviedb.org/tv/123")]
    assert content.footer == "媒体库通知 Pro"
    plain = content.plain_text()
    assert "📺 季集：S01E21 - 示例集" in plain
    assert "⏱️ 播放进度：▰▰▰▰▰▰▰▱▱▱ 72.4%" in plain

    plugin.post_message = Mock()
    plugin._post_context("playback_stopped", _sample(), "标题", "纯文本")
    kwargs = plugin.post_message.call_args.kwargs
    assert kwargs["mtype"] == MessageType.MediaServer
    assert kwargs["rich_content"] == content
    assert kwargs["title"] == "标题"
    assert kwargs["text"] == content.plain_text()
    assert kwargs["image"] == "https://image.tmdb.org/t/p/w500/poster.jpg"
    assert "link" not in kwargs


def test_legacy_335_rich_message_html_uses_table_and_collapsible_quote():
    card = FieldTemplateRenderer(default_field_configs()).render_card("library_added", _sample())
    source = render_card_html(card, "https://image.tmdb.org/t/p/w500/poster.jpg")
    assert source.startswith('<img src="https://image.tmdb.org/t/p/w500/poster.jpg">')
    assert "<h3>📂 已入库 1 个文件<br>兰香如故 (2026)</h3>" in source
    assert "<table bordered striped compact><tbody>" in source
    assert "<blockquote expandable><b>📖 剧情简介</b><br>一段剧情简介。</blockquote>" in source
    assert '<a href="https://www.themoviedb.org/tv/123">TMDB 详情</a>' in source
    assert "<footer>媒体库通知 Pro</footer>" in source

    unsafe = dict(_sample(), overview="<script>@all</script>")
    escaped = render_card_html(
        FieldTemplateRenderer(default_field_configs()).render_card("library_added", unsafe)
    )
    assert "<script>" not in escaped
    assert "&lt;script&gt;@" in escaped and "@\u200b" in escaped


def test_v3_335_posts_rich_message_html_when_full_structural_sdk_missing(monkeypatch):
    import app.plugins.mediaservernotifypro as plugin_module

    plugin = _plugin()
    plugin.post_message = Mock()
    monkeypatch.setattr(plugin_module, "_HAS_FULL_NOTIFICATION", False)
    monkeypatch.setattr(plugin_module, "_HAS_LEGACY_RICH_MESSAGE", True)
    plugin._post_context("playback_stopped", _sample(), "标题", "纯文本")
    kwargs = plugin.post_message.call_args.kwargs
    assert kwargs["rich_message_format"] == "html"
    assert "<h3>⏹️ 停止播放<br>兰香如故 (2026)</h3>" in kwargs["rich_message"]
    assert "▰▰▰▰▰▰▰▱▱▱ 72.4%" in kwargs["rich_message"]
    assert kwargs["text"] == "纯文本"
    assert kwargs["image"] == "https://image.tmdb.org/t/p/w500/poster.jpg"
    assert "rich_content" not in kwargs


def test_v3_falls_back_to_plain_message_when_rich_content_is_unavailable(monkeypatch):
    import app.plugins.mediaservernotifypro as plugin_module

    plugin = _plugin()
    plugin.post_message = Mock()
    monkeypatch.setattr(plugin_module, "NotificationContent", None)
    plugin._post_context("playback_stopped", _sample(), "标题", "纯文本")
    kwargs = plugin.post_message.call_args.kwargs
    assert "rich_content" not in kwargs
    assert kwargs["title"] == "标题"
    assert kwargs["text"] == "纯文本"
    assert kwargs["image"] == "https://image.tmdb.org/t/p/w500/poster.jpg"
    assert kwargs["link"] == "https://www.themoviedb.org/tv/123"

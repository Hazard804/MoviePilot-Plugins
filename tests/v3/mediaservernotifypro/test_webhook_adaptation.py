"""Emby/Jellyfin Webhook 适配：事件别名、报文兼容、剧集去重与聚合。"""

from types import SimpleNamespace

from app.plugins.mediaservernotifypro import MediaServerNotifyPro
from app.plugins.mediaservernotifypro.core import ACTION_ALIASES


def _plugin() -> MediaServerNotifyPro:
    plugin = object.__new__(MediaServerNotifyPro)
    plugin._initialize_core()
    return plugin


def _emby_episode_event(series_id: str, episode_item_id: str, season: int, episode: int):
    return SimpleNamespace(
        event="library.new",
        channel="emby",
        server_name="Emby",
        item_type="TV",
        item_name="示例剧",
        item_id=series_id,
        season_id=season,
        episode_id=episode,
        json_object={
            "Event": "library.new",
            "Server": {"Name": "Emby"},
            "Item": {
                "Id": episode_item_id,
                "SeriesId": series_id,
                "Type": "Episode",
                "SeriesName": "示例剧",
                "Name": f"第{episode}集",
                "ParentIndexNumber": season,
                "IndexNumber": episode,
            },
        },
    )


def test_action_aliases_cover_emby_and_jellyfin_event_names():
    expected = {
        "library.new": "library_added",
        "itemadded": "library_added",
        "item.added": "library_added",
        "library.deleted": "library_deleted",
        "itemdeleted": "library_deleted",
        "item.removed": "library_deleted",
        "playback.start": "playback_started",
        "playbackstart": "playback_started",
        "playback.pause": "playback_paused",
        "playbackpause": "playback_paused",
        "playback.unpause": "playback_resumed",
        "playbackunpause": "playback_resumed",
        "playback.stop": "playback_stopped",
        "playbackstop": "playback_stopped",
        "user.authenticated": "auth_success",
        "userauthenticated": "auth_success",
        "authenticationsuccess": "auth_success",
        "user.authenticationfailed": "auth_failed",
        "userauthenticationfailed": "auth_failed",
        "authenticationfailure": "auth_failed",
        "item.rate": "rated",
        "item.markplayed": "rated",
        "item.markunplayed": "rated",
        "itemmarkplayed": "rated",
        "itemmarkunplayed": "rated",
        "userdatasaved": "rated",
        "system.webhooktest": "test",
        "system.notificationtest": "test",
    }
    for raw_event, action in expected.items():
        assert ACTION_ALIASES.get(raw_event) == action


def test_dedupe_key_distinguishes_emby_episodes_sharing_series_id():
    plugin = _plugin()
    context = {"server": "Emby", "channel": "emby"}
    first = _emby_episode_event("series-1", "episode-101", 1, 1)
    second = _emby_episode_event("series-1", "episode-102", 1, 2)

    first_key = plugin._dedupe_key(first, "library_added", context)
    assert first_key == plugin._dedupe_key(first, "library_added", context)
    assert first_key != plugin._dedupe_key(second, "library_added", context)


def test_two_new_emby_episodes_are_both_pushed_despite_dedupe_window():
    plugin = _plugin()
    plugin._enabled = True
    plugin._accepting_events = True
    plugin._types = ["library_added"]
    plugin._aggregate_enabled = False
    plugin._dedupe_library = 30
    plugin._dedupe_playback = 30
    plugin._service_allowed = lambda info: True
    plugin._match_library = lambda info, context: False
    plugin._enrich_context = lambda info, context: None
    plugin._apply_local_image_fallback = lambda info, context: None
    posted = []
    plugin._post_context = lambda action, context, title, body: posted.append(context)

    first = _emby_episode_event("series-1", "episode-101", 1, 1)
    second = _emby_episode_event("series-1", "episode-102", 1, 2)
    plugin.handle_webhook(SimpleNamespace(event_data=first))
    plugin.handle_webhook(SimpleNamespace(event_data=second))

    assert len(posted) == 2
    assert [context["season_episode"] for context in posted] == ["S01E01 - 第1集", "S01E02 - 第2集"]


def test_emby_payload_prefers_full_overview_and_fills_session_user_and_progress():
    plugin = _plugin()
    info = SimpleNamespace(
        channel="emby",
        server_name="",
        item_id="series-1",
        item_name="示例剧",
        season_id=1,
        episode_id=2,
        media_type="Episode",
        percentage=None,
        overview="被宿主截断的简介...",
        user_name=None,
        device_name=None,
        client=None,
        ip=None,
        image_url=None,
        json_object={
            "Event": "playback.start",
            "Item": {
                "Id": "episode-1",
                "SeriesId": "series-1",
                "Type": "Episode",
                "SeriesName": "示例剧",
                "Name": "示例集",
                "Overview": "完整简介" * 40,
                "ParentIndexNumber": 1,
                "IndexNumber": 2,
                "RunTimeTicks": 10_000_000_000,
            },
            "Session": {
                "Id": "session-1",
                "RemoteEndPoint": "10.0.0.9",
                "DeviceName": "客厅电视",
                "Client": "Emby Web",
            },
            "PlaybackInfo": {"PositionTicks": 2_500_000_000},
            "User": {"Name": "Alice"},
            "Server": {"Name": "家庭 Emby"},
        },
    )

    context = plugin._base_context(info, "playback_started")

    assert context["title"] == "示例剧"
    assert context["display_name"] == "示例剧"
    assert context["season_episode"] == "S01E02 - 示例集"
    assert context["overview"].startswith("完整简介")
    assert context["overview"] != info.overview
    assert context["progress"] == "25%"
    assert context["user"] == "Alice"
    assert context["device"] == "客厅电视 · Emby Web"
    assert context["client"] == "Emby Web"
    assert context["ip"] == "10.0.0.9"
    assert context["server"] == "家庭 Emby"


def test_jellyfin_flat_payload_is_supported():
    plugin = _plugin()
    info = SimpleNamespace(
        channel="jellyfin",
        server_name="Jellyfin",
        item_id="episode-9",
        item_name="某剧 S2E3 单集名",
        item_type="TV",
        season_id=2,
        episode_id=3,
        media_type="Episode",
        percentage=None,
        overview="截断简介",
        user_name="Bob",
        device_name="Edge Chromium",
        client="Jellyfin Web",
        ip=None,
        image_url=None,
        json_object={
            "NotificationType": "PlaybackStop",
            "ItemId": "episode-9",
            "ItemType": "Episode",
            "Name": "单集名",
            "SeriesName": "某剧",
            "Year": 2025,
            "Overview": "完整 Jellyfin 简介",
            "RunTimeTicks": 10_000_000_000,
            "PlaybackPositionTicks": 5_000_000_000,
            "RemoteEndPoint": "192.168.1.8",
            "DeviceName": "Edge Chromium",
            "ClientName": "Jellyfin Web",
            "NotificationUsername": "Bob",
        },
    )

    context = plugin._base_context(info, "playback_stopped")

    assert context["title"] == "某剧"
    assert context["year"] == 2025
    assert context["season_episode"] == "S02E03 - 单集名"
    assert context["overview"] == "完整 Jellyfin 简介"
    assert context["progress"] == "50%"
    assert context["user"] == "Bob"
    assert context["device"] == "Edge Chromium · Jellyfin Web"
    assert context["ip"] == "192.168.1.8"

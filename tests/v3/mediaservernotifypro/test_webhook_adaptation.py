"""Emby/Jellyfin Webhook 适配：事件别名、报文兼容、剧集去重与聚合。"""

from types import SimpleNamespace

from app.plugins.mediaservernotifypro import MediaServerNotifyPro
from app.plugins.mediaservernotifypro.core import (
    ACTION_ALIASES,
    ACTION_DESCRIPTIONS,
    ACTION_FIELDS,
    ACTION_ICONS,
    ACTION_LABELS,
    DEFAULT_ENABLED_FIELDS,
    DEFAULT_ENABLED_TYPES,
    FIELD_CATALOG,
    FIELD_CONFIG_VERSION,
    default_field_configs,
    migrate_enabled_types,
)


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
        "library.new.music": "library_added",
        "itemadded": "library_added",
        "item.added": "library_added",
        "library.updated": "library_updated",
        "metadata.update": "library_updated",
        "image.update": "library_updated",
        "library.deleted": "library_deleted",
        "itemdeleted": "library_deleted",
        "item.removed": "library_deleted",
        "playback.start": "playback_started",
        "playbackstart": "playback_started",
        "playback.progress": "playback_progress",
        "playbackprogress": "playback_progress",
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
        "user.lockedout": "user_locked",
        "user.locked": "user_locked",
        "usercreated": "user_created",
        "userdeleted": "user_deleted",
        "userpasswordchanged": "user_password_changed",
        "user.policyupdated": "user_policy_updated",
        "item.rate": "rated",
        "item.markplayed": "mark_played",
        "item.markunplayed": "mark_unplayed",
        "itemmarkplayed": "mark_played",
        "itemmarkunplayed": "mark_unplayed",
        "userdatasaved": "rated",
        "system.updateavailable": "system_update_available",
        "system.updated": "system_updated",
        "system.serverrestartrequired": "server_restart_required",
        "system.restartrequired": "server_restart_required",
        "pendingrestart": "server_restart_required",
        "system.serverstartup": "server_startup",
        "system.started": "server_startup",
        "system.shuttingdown": "server_shutdown",
        "system.webhooktest": "test",
        "system.notificationtest": "test",
        "scheduledtasks.completed": "task_completed",
        "task.completed": "task_completed",
        "scheduledtasks.failed": "task_failed",
        "task.failed": "task_failed",
        "plugin.installed": "plugin_installed",
        "plugins.plugininstalled": "plugin_installed",
        "plugin.updated": "plugin_updated",
        "plugin.uninstalled": "plugin_uninstalled",
        "plugin.installfailed": "plugin_failed",
        "recording.scheduled": "recording_scheduled",
        "livetv.recording.scheduled": "recording_scheduled",
        "recording.started": "recording_started",
        "livetv.recordingstarted": "recording_started",
        "recording.completed": "recording_completed",
        "livetv.recordingended": "recording_completed",
        "recording.cancelled": "recording_cancelled",
        "livetv.recording.series.cancelled": "recording_cancelled",
        "recording.failed": "recording_failed",
        "livetv.recordingerror": "recording_failed",
        "external.externalnotification": "external_notification",
        "external.notification": "external_notification",
        "device.cameraimageuploaded": "camera_uploaded",
        "camera.imageuploaded": "camera_uploaded",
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


def test_auth_failed_reads_device_info_user_and_ip():
    plugin = _plugin()
    info = SimpleNamespace(
        channel="emby",
        server_name="Emby",
        json_object={
            "Event": "user.authenticationfailed",
            "Title": "认证失败",
            "Server": {"Name": "Emby"},
            "DeviceInfo": {
                "Name": "客厅电视",
                "AppName": "Emby Theater",
                "IpAddress": "10.0.0.8",
                "LastUserName": "Bob",
            },
        },
    )

    context = plugin._base_context(info, "auth_failed")

    assert context["user"] == "Bob"
    assert context["device"] == "客厅电视 · Emby Theater"
    assert context["ip"] == "10.0.0.8"
    assert context["display_name"] == ""


def test_plugin_and_system_events_build_version_and_detail_fields():
    plugin = _plugin()
    plugin_info = SimpleNamespace(
        channel="emby",
        server_name="Emby",
        json_object={
            "Event": "plugin.installed",
            "Title": "Plugin installed",
            "Server": {"Name": "Emby"},
            "PluginInfo": {
                "Name": "Trailers",
                "Version": "1.2.3",
                "Id": "trailers",
                "Description": "Trailer plugin",
            },
        },
    )
    plugin_context = plugin._base_context(plugin_info, "plugin_installed")
    assert plugin_context["display_name"] == "Trailers"
    assert plugin_context["version"] == "1.2.3"
    assert plugin_context["detail"] == "Trailer plugin"

    update_info = SimpleNamespace(
        channel="emby",
        server_name="Emby",
        json_object={
            "Event": "system.updateavailable",
            "Title": "Emby Server 4.9.0 available",
            "Server": {"Name": "Emby"},
            "PackageVersionInfo": {
                "name": "Emby Server",
                "versionStr": "4.9.0.0",
                "description": "Release notes",
            },
        },
    )
    update_context = plugin._base_context(update_info, "system_update_available")
    assert update_context["display_name"] == "Emby Server"
    assert update_context["version"] == "4.9.0.0"
    assert update_context["detail"] == "Release notes"


def test_task_recording_and_external_notifications_are_parsed():
    plugin = _plugin()
    task_info = SimpleNamespace(
        channel="emby",
        server_name="Emby",
        json_object={
            "Event": "scheduledtasks.completed",
            "Title": "Emby 上 扫描媒体库 已完成",
            "Description": "运行时间：00:01:23",
            "Server": {"Name": "Emby"},
        },
    )
    task_context = plugin._base_context(task_info, "task_completed")
    assert task_context["display_name"] == "Emby 上 扫描媒体库 已完成"
    assert task_context["detail"] == "运行时间：00:01:23"

    recording_info = SimpleNamespace(
        channel="emby",
        server_name="Emby",
        json_object={
            "Event": "recording.started",
            "Title": "Recording started",
            "Server": {"Name": "Emby"},
            "TimerInfo": {
                "ProgramInfo": {
                    "Name": "晚间新闻",
                    "Overview": "每日新闻节目",
                    "ParentIndexNumber": 1,
                    "IndexNumber": 2,
                }
            },
        },
    )
    recording_context = plugin._base_context(recording_info, "recording_started")
    assert recording_context["title"] == "晚间新闻"
    assert recording_context["display_name"] == "晚间新闻"
    assert recording_context["season_episode"].startswith("S01E02")
    assert recording_context["overview"] == "每日新闻节目"

    external_info = SimpleNamespace(
        channel="emby",
        server_name="Emby",
        json_object={
            "Event": "external.externalnotification",
            "Title": "外部消息标题",
            "Description": "外部消息内容",
            "Server": {"Name": "Emby"},
            "User": {"Name": "Alice"},
        },
    )
    external_context = plugin._base_context(external_info, "external_notification")
    assert external_context["display_name"] == "外部消息标题"
    assert external_context["detail"] == "外部消息内容"
    assert external_context["user"] == "Alice"


def test_enabled_type_migration_splits_legacy_rated_into_mark_actions():
    migrated, changed = migrate_enabled_types(["library_added", "rated"], 2)
    assert changed is True
    assert "rated" in migrated
    assert "mark_played" in migrated
    assert "mark_unplayed" in migrated

    stable, changed_again = migrate_enabled_types(migrated, FIELD_CONFIG_VERSION)
    assert changed_again is False
    assert stable == migrated

    untouched, untouched_changed = migrate_enabled_types(["library_added"], 2)
    assert untouched_changed is False
    assert untouched == ["library_added"]


def test_default_enabled_types_keep_new_optional_events_off():
    assert set(DEFAULT_ENABLED_TYPES) <= set(ACTION_LABELS)
    assert {"mark_played", "mark_unplayed", "rated"} <= set(DEFAULT_ENABLED_TYPES)
    assert "playback_progress" not in DEFAULT_ENABLED_TYPES
    assert "plugin_installed" not in DEFAULT_ENABLED_TYPES
    assert "recording_started" not in DEFAULT_ENABLED_TYPES


def test_all_actions_have_complete_metadata_and_fields():
    actions = set(ACTION_LABELS)
    assert actions == set(ACTION_ICONS)
    assert actions == set(ACTION_DESCRIPTIONS)
    assert actions == set(ACTION_FIELDS)
    assert actions == set(DEFAULT_ENABLED_FIELDS)
    configs = default_field_configs()
    assert set(configs) == actions
    for action, rows in configs.items():
        assert rows, action
        allowed = set(ACTION_FIELDS[action])
        assert {row["key"] for row in rows} == allowed
        for row in rows:
            assert row["key"] in FIELD_CATALOG, (action, row)

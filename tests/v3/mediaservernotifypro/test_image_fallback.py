"""无远程封面时回退 Emby/Jellyfin 本地截图（分集自动截取画面与缩略图）。"""

from types import SimpleNamespace
from unittest.mock import Mock

from app.plugins.mediaservernotifypro import MediaServerNotifyPro
from app.plugins.mediaservernotifypro import core as core_module
from app.plugins.mediaservernotifypro.core import build_server_image_url


def _plugin(service=None) -> MediaServerNotifyPro:
    plugin = object.__new__(MediaServerNotifyPro)
    plugin._initialize_core()
    plugin._service = Mock(return_value=service)  # type: ignore[method-assign]
    return plugin


def _info(channel: str = "emby", item_id: str = "episode-1", **item) -> SimpleNamespace:
    return SimpleNamespace(
        channel=channel,
        server_name="家庭媒体库",
        media_type=item.get("Type", "Episode"),
        item_id=item_id,
        json_object={"Item": item},
    )


def test_build_server_image_url_encodes_tag_and_api_key():
    url = build_server_image_url(
        "https://emby.example.com/",
        "episode-1",
        "Primary",
        "tag a",
        "key&b",
    )
    assert url == (
        "https://emby.example.com/Items/episode-1/Images/Primary"
        "?tag=tag%20a&api_key=key%26b"
    )
    assert build_server_image_url("", "episode-1", "Primary") is None
    assert build_server_image_url("ftp://emby", "episode-1", "Primary") is None
    assert build_server_image_url("https://emby.example.com/", "", "Primary") is None
    assert build_server_image_url("https://emby.example.com/", "episode-1", "Thumb", "", "key") == (
        "https://emby.example.com/Items/episode-1/Images/Thumb?api_key=key"
    )


def test_emby_episode_fallback_uses_local_primary_screenshot(monkeypatch):
    instance = SimpleNamespace(
        _playhost="https://emby.example.com/",
        _host="http://192.168.1.10:8096/",
        _apikey="secret key",
    )
    plugin = _plugin(SimpleNamespace(instance=instance))
    probe = Mock(return_value=False)
    monkeypatch.setattr(core_module, "probe_image_url", probe)
    info = _info(
        Id="episode-1",
        SeriesId="series-1",
        Type="Episode",
        ImageTags={"Primary": "primary-tag"},
    )
    context = {"_action": "library_added", "_image": None, "channel": "emby"}

    plugin._apply_local_image_fallback(info, context)

    assert context["_image"] == (
        "https://emby.example.com/Items/episode-1/Images/Primary"
        "?tag=primary-tag&api_key=secret%20key"
    )
    probe.assert_not_called()


def test_existing_remote_image_is_kept_without_touching_media_server():
    plugin = _plugin(SimpleNamespace(instance=SimpleNamespace()))
    info = _info(Id="episode-1", SeriesId="series-1", Type="Episode", ImageTags={"Primary": "tag"})
    context = {
        "_action": "playback_started",
        "_image": "https://image.tmdb.org/t/p/w500/poster.jpg",
    }

    plugin._apply_local_image_fallback(info, context)

    assert context["_image"] == "https://image.tmdb.org/t/p/w500/poster.jpg"
    plugin._service.assert_not_called()


def test_jellyfin_episode_probes_untagged_thumb_when_primary_missing(monkeypatch):
    instance = SimpleNamespace(_playhost="", _host="http://jellyfin.local:8096/", _apikey="token")
    plugin = _plugin(SimpleNamespace(instance=instance))
    calls = []

    def fake_probe(url: str) -> bool:
        calls.append(url)
        return url.endswith("/Items/episode-2/Images/Thumb?api_key=token")

    monkeypatch.setattr(core_module, "probe_image_url", fake_probe)
    info = _info(
        channel="jellyfin",
        item_id="series-2",
        Id="episode-2",
        SeriesId="series-2",
        Type="Episode",
    )
    context = {"_action": "playback_started", "channel": "jellyfin"}

    plugin._apply_local_image_fallback(info, context)

    assert context["_image"] == (
        "http://jellyfin.local:8096/Items/episode-2/Images/Thumb?api_key=token"
    )
    assert calls[0] == "http://jellyfin.local:8096/Items/episode-2/Images/Primary?api_key=token"


def test_fallback_prefers_series_poster_over_backdrop_when_screenshot_absent(monkeypatch):
    instance = SimpleNamespace(_playhost="https://emby.example.com/", _apikey="key")
    plugin = _plugin(SimpleNamespace(instance=instance))
    monkeypatch.setattr(core_module, "probe_image_url", Mock(return_value=False))
    info = _info(
        item_id="series-3",
        Id="episode-3",
        SeriesId="series-3",
        Type="Episode",
        SeriesPrimaryImageTag="series-primary-tag",
        ParentBackdropItemId="series-3",
        ParentBackdropImageTags=["series-backdrop-tag"],
    )
    context = {"_action": "playback_started", "channel": "emby"}

    plugin._apply_local_image_fallback(info, context)

    assert context["_image"] == (
        "https://emby.example.com/Items/series-3/Images/Primary"
        "?tag=series-primary-tag&api_key=key"
    )


def test_jellyfin_flat_payload_uses_item_id_and_image_tags():
    instance = SimpleNamespace(_playhost="https://jellyfin.example.com/", _apikey="token")
    plugin = _plugin(SimpleNamespace(instance=instance))
    info = SimpleNamespace(
        channel="jellyfin",
        server_name="Jellyfin",
        media_type="Episode",
        item_id="episode-77",
        json_object={
            "NotificationType": "ItemAdded",
            "ItemId": "episode-77",
            "ItemType": "Episode",
            "SeriesId": "series-77",
            "ImageTags": {"Primary": "jellyfin-primary-tag"},
        },
    )
    context = {"_action": "library_added", "_image": None, "channel": "jellyfin"}

    plugin._apply_local_image_fallback(info, context)

    assert context["_image"] == (
        "https://jellyfin.example.com/Items/episode-77/Images/Primary"
        "?tag=jellyfin-primary-tag&api_key=token"
    )


def test_fallback_skips_auth_events_and_unsupported_servers(monkeypatch):
    probe = Mock(return_value=True)
    monkeypatch.setattr(core_module, "probe_image_url", probe)
    instance = SimpleNamespace(_playhost="https://emby.example.com/", _apikey="key")

    auth_plugin = _plugin(SimpleNamespace(instance=instance))
    auth_context = {"_action": "auth_success", "_image": None, "channel": "emby"}
    auth_plugin._apply_local_image_fallback(
        _info(Id="episode-4", SeriesId="series-4", Type="Episode"), auth_context
    )
    assert auth_context["_image"] is None
    auth_plugin._service.assert_not_called()

    plex_plugin = _plugin(SimpleNamespace(instance=instance))
    plex_context = {"_action": "library_added", "_image": None, "channel": "plex"}
    plex_plugin._apply_local_image_fallback(
        _info(channel="plex", Id="movie-1", Type="Movie", ImageTags={"Primary": "tag"}),
        plex_context,
    )
    assert plex_context["_image"] is None
    probe.assert_not_called()


def test_fallback_returns_none_when_no_candidate_is_reachable(monkeypatch):
    instance = SimpleNamespace(_playhost="https://emby.example.com/", _apikey="key")
    plugin = _plugin(SimpleNamespace(instance=instance))
    probe = Mock(return_value=False)
    monkeypatch.setattr(core_module, "probe_image_url", probe)
    info = _info(Id="episode-5", SeriesId="series-5", Type="Episode")
    context = {"_action": "library_added", "channel": "emby"}

    plugin._apply_local_image_fallback(info, context)

    assert context["_image"] is None
    assert probe.call_count == 3

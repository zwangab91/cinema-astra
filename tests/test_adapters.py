import base64
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from cinema_astra.adapters import Adapters
from cinema_astra.assets import probe
from cinema_astra.plan import SpeechRequest, VideoRequest
from cinema_astra.routes import FilmError, resolve
from cinema_astra.transports import Client, Fal, price_of


def response(data, status=200):
    return SimpleNamespace(status_code=status, json=lambda: data)


def test_gemini_pcm_uses_reported_sample_rate(tmp_path):
    http = Mock()
    http.post.return_value = response({"candidates": [{"content": {"parts": [{"inlineData": {
        "mimeType": "audio/L16;rate=16000", "data": base64.b64encode(b"\x00\x00"*16000).decode()}}]}}],
        "modelVersion": "provider-reported-revision"})
    adapter = Adapters(tmp_path, gemini=Client(api_key="test-key", session=http))
    request = SpeechRequest("speech:D01", "gemini:gemini-3.8-flash-tts", "天母。",
                            settings={"voice": "Charon", "delivery": "Quiet question"})
    output = adapter.submit(request, resolve(request.route, "speech"), {"id": "abc", "request": {"references": []}, "inputs": {}})
    receipt = output["receipt"]
    meta = probe(tmp_path/receipt["path"], "speech")
    assert meta["sample_rate"] == 16000 and meta["duration"] == 1
    assert receipt["reported_model"] == "provider-reported-revision"
    sent = http.post.call_args.kwargs
    assert sent["json"]["contents"][0]["parts"][0]["text"] == "天母。"
    assert sent["json"]["contents"][0]["parts"][0]["speechMetadata"]["style"] == "Quiet question"
    assert sent["allow_redirects"] is False


def test_failed_post_is_not_retried():
    http = Mock()
    http.post.return_value = response({}, 503)
    with pytest.raises(FilmError, match="no automatic"):
        Client(api_key="test", session=http)._post("https://generativelanguage.googleapis.com/v1beta/interactions", {})
    assert http.post.call_count == 1


def test_fal_ticket_does_not_send_credentials_to_another_host():
    http = Mock()
    with pytest.raises(FilmError, match="queue host"):
        Fal(key="test", session=http).wait({"status_url": "https://example.com/status", "response_url": "https://queue.fal.run/result"}, "fixture")
    http.get.assert_not_called()


def test_gemini_download_does_not_leak_api_key(tmp_path):
    http = Mock()
    http.get.side_effect = [response({"status": "completed", "output_video": {"uri": "https://storage.example/video.mp4"}}),
                            SimpleNamespace(status_code=200, content=b"synthetic-test-bytes")]
    adapter = Adapters(tmp_path, gemini=Client(api_key="test", session=http))
    request = VideoRequest("video:T01", "gemini:gemini-omni-1.2-flash", "Movement")
    adapter.collect(request, resolve(request.route, "video"), {"id": "abc", "ticket": {"provider": "gemini", "id": "interaction123"}})
    assert http.get.call_args_list[0].kwargs["headers"]["x-goog-api-key"] == "test"
    assert http.get.call_args_list[1].kwargs["headers"] == {}


def test_image_token_price_uses_selected_catalog_entry():
    route = resolve("gemini:gemini-nano-banana-3", "image")
    amount = price_of(route, {"promptTokenCount": 100, "candidatesTokenCount": 1000,
                              "candidatesTokensDetails": [{"modality": "IMAGE", "tokenCount": 1000}]})
    assert amount == pytest.approx(.03015)

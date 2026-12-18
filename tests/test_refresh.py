import pytest
import requests

from publish.refresh import refresh_dataset
from tests.test_ttapi import Resp

ENV = {"PBI_TENANT_ID": "t", "PBI_CLIENT_ID": "c", "PBI_CLIENT_SECRET": "s",
       "PBI_WORKSPACE_ID": "w1", "PBI_DATASET_ID": "d1"}


class S:
    def __init__(self, status=202):
        self.posts, self.status = [], status

    def post(self, url, data=None, json=None, headers=None, timeout=None):
        self.posts.append((url, data, json, headers))
        if "oauth2" in url:
            return Resp({"access_token": "pbi-token"})
        return Resp({}, self.status)


def test_refresh_posts_to_the_dataset_with_bearer_token():
    s = S()
    refresh_dataset(ENV, s)
    token_url, data, *_ = s.posts[0]
    assert token_url == "https://login.microsoftonline.com/t/oauth2/v2.0/token"
    assert data["scope"] == "https://analysis.windows.net/powerbi/api/.default"
    url, _, body, headers = s.posts[1]
    assert url == "https://api.powerbi.com/v1.0/myorg/groups/w1/datasets/d1/refreshes"
    assert headers["Authorization"] == "Bearer pbi-token" and body == {"notifyOption": "NoNotification"}


def test_missing_settings_named_in_error():
    with pytest.raises(SystemExit) as e:
        refresh_dataset({k: v for k, v in ENV.items() if k != "PBI_DATASET_ID"}, S())
    assert "PBI_DATASET_ID" in str(e.value)


def test_refresh_http_error_propagates():
    with pytest.raises(requests.HTTPError):
        refresh_dataset(ENV, S(status=403))

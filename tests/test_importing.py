import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory

from wine_cellar.apps.core.import_views import BaseCsvImportView
from wine_cellar.apps.core.importing import parse_import_excel


class FakeWorksheet:
    max_row = 2

    def iter_rows(self, values_only=True):
        yield ("name", "type", "country")
        yield ("Wine A", "Red")


class FakeWorkbook:
    sheetnames = ["Sheet1"]
    active = FakeWorksheet()


def test_parse_import_excel_handles_short_rows(monkeypatch):
    uploaded_file = SimpleUploadedFile("wines.xlsx", b"stub")

    monkeypatch.setattr(
        "wine_cellar.apps.core.importing.load_workbook",
        lambda *args, **kwargs: FakeWorkbook(),
    )

    headers, rows = parse_import_excel(uploaded_file)

    assert headers == ["name", "type", "country"]
    assert rows == [{"name": "Wine A", "type": "Red", "country": ""}]


@pytest.mark.parametrize(
    "fallback_url",
    ["/wines/", "/wines/import/?page=2", "https://testserver/wines/"],
)
def test_safe_redirect_allows_internal_urls(fallback_url):
    request = RequestFactory().get("/wines/import/", secure=True)

    response = BaseCsvImportView()._safe_redirect(request, fallback_url)

    assert response.status_code == 302
    assert response.url == fallback_url


@pytest.mark.parametrize(
    "fallback_url",
    [
        "//evil.example/path",
        "/\\evil.example/path",
        "https://evil.example/",
        "http://testserver/wines/",
    ],
)
def test_safe_redirect_falls_back_to_root_for_external_urls(fallback_url):
    request = RequestFactory().get("/wines/import/", secure=True)

    response = BaseCsvImportView()._safe_redirect(request, fallback_url)

    assert response.status_code == 302
    assert response.url == "/"


def test_safe_redirect_allows_http_target_on_http_request():
    request = RequestFactory().get("/wines/import/")

    response = BaseCsvImportView()._safe_redirect(request, "http://testserver/wines/")

    assert response.url == "http://testserver/wines/"

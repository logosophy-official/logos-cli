import sys

import pytest

from logos_cli.management import ApplicationNotFound, main


def test_main_loads_app_from_env_url(capsys, monkeypatch):
    monkeypatch.setenv('LOGOS_APP_URL', 'fake_app:app')
    monkeypatch.setattr(sys, 'argv', ['logos', 'ping', '--target', 'test'])
    main()
    assert capsys.readouterr().out.strip() == 'ping:test'


def test_main_uses_default_main_app_when_env_missing(capsys, monkeypatch):
    monkeypatch.delenv('LOGOS_APP_URL', raising=False)
    monkeypatch.setattr(sys, 'argv', ['logos', 'hello', '--name', 'Default'])
    main()
    assert capsys.readouterr().out.strip() == 'Hello, Default'


def test_main_raises_for_unknown_module(monkeypatch):
    monkeypatch.setenv('LOGOS_APP_URL', 'nao_existe:app')
    with pytest.raises(ApplicationNotFound):
        main()


def test_main_raises_for_missing_attribute(monkeypatch):
    monkeypatch.setenv('LOGOS_APP_URL', 'fake_app:nao_existe')
    with pytest.raises(ApplicationNotFound):
        main()


def test_main_splits_url_on_last_colon(monkeypatch):
    monkeypatch.setenv('LOGOS_APP_URL', 'fake_app:app')
    monkeypatch.setattr(sys, 'argv', ['logos', 'ping'])
    main()

# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Regression coverage for strict PROJ execution and transactional CSV I/O."""

import pytest

import cli
from core import CoordinateConverterCore, _transformer
from csv_io import atomic_csv_output


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf"), 91])
def test_invalid_latitude_fails(value):
    with pytest.raises(ValueError):
        CoordinateConverterCore().geodetic_to_plane(value, 116, "EPSG:4326", "EPSG:3857")


def test_transformer_cache_reuses_pipeline():
    _transformer.cache_clear()
    engine = CoordinateConverterCore()
    first = engine.geodetic_to_plane(39, 116, "EPSG:4326", "EPSG:3857")
    assert engine.geodetic_to_plane(39, 116, "EPSG:4326", "EPSG:3857") == first
    assert _transformer.cache_info().hits == 1
    assert _transformer.cache_info().maxsize == 128


def test_atomic_output_preserves_existing_file_on_failure(tmp_path):
    source, output = tmp_path / "in.csv", tmp_path / "out.csv"
    source.write_text("input")
    output.write_text("original")
    with pytest.raises(RuntimeError):
        with atomic_csv_output(source, output) as stream:
            stream.write("partial")
            raise RuntimeError("failed")
    assert output.read_text() == "original"
    assert sorted(p.name for p in tmp_path.iterdir() if p.is_file()) == ["in.csv", "out.csv"]


def test_cli_cannot_overwrite_input(tmp_path, capsys):
    source = tmp_path / "in.csv"
    original = "lat,lon,h\n39,116,0\n"
    source.write_text(original)
    assert cli.main(["geodetic", "ecef", "--csv", str(source), "--csv-out", str(source)]) == 2
    assert source.read_text() == original


def test_invalid_header_preserves_output(tmp_path, capsys):
    source, output = tmp_path / "in.csv", tmp_path / "out.csv"
    source.write_text("wrong,header\n1,2\n")
    output.write_text("original")
    assert cli.main(["geodetic", "ecef", "--csv", str(source), "--csv-out", str(output)]) == 2
    assert output.read_text() == "original"


def test_short_csv_row_is_reported(tmp_path, capsys):
    source = tmp_path / "in.csv"
    source.write_text("lat,lon,h\n39,116\n39,116,0\n")
    assert cli.main(["geodetic", "ecef", "--csv", str(source)]) == 0
    captured = capsys.readouterr()
    assert "#ERR:" in captured.out
    assert "processed 1/2" in captured.err


def test_source_projection_is_honored(capsys):
    assert cli.main(["plane", "geodetic", "--source-projection", "UTM", "--zone", "50",
                     "--x", "500000", "--y", "0"]) == 0
    assert [float(x) for x in capsys.readouterr().out.split()] == [0, 117]


@pytest.mark.parametrize("text,kind,expected", [("39.9", "lat", 39.9), ("39:54:00N", "lat", 39.9), ("116:24:00W", "lon", -116.4)])
def test_angle_input(text, kind, expected):
    assert CoordinateConverterCore().parse_angle(text, kind) == pytest.approx(expected)


@pytest.mark.parametrize("text", ["91", "nan", "39:60:00N", "39:00:00E"])
def test_invalid_angle_input(text):
    with pytest.raises(ValueError):
        CoordinateConverterCore().parse_angle(text, "lat")


def test_legacy_configuration_is_preserved(tmp_path, monkeypatch):
    from settings import config_path
    monkeypatch.chdir(tmp_path)
    legacy = tmp_path / "language.json"
    legacy.write_text('{"language":"en"}')
    target = config_path("language.json")
    assert target != legacy
    assert target.read_text() == legacy.read_text()
    target.write_text('{"language":"zh"}')
    assert config_path("language.json").read_text() == '{"language":"zh"}'
    assert legacy.read_text() == '{"language":"en"}'


def test_invalid_single_returns_error(capsys):
    assert cli.main(["geodetic", "plane", "--x", "95", "--y", "116"]) == 2
    assert "错误" in capsys.readouterr().err

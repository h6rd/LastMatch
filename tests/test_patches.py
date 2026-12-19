import xml.etree.ElementTree as ET

import pytest

from d2pfx.build.patches import PatchError, patch_css, patch_last_match_xml, patch_manager_xml

VANILLA_XML = """<root>
\t<styles>
\t\t<include src="s2r://panorama/styles/dotastyles.vcss" />
\t</styles>
\t<DOTADashboardBackgroundLastMatch>
\t\t<DOTAScenePanel id="BackgroundScene" map="m" />
\t\t<Panel class="BackgroundFadeOverlay" />
\t\t<Panel id="DetailsContainer">
\t\t\t<Panel id="Items" />
\t\t\t<TextButton id="ViewDetailsButton" text="x" />
\t\t</Panel>
\t</DOTADashboardBackgroundLastMatch>
</root>"""

MANAGER_XML = '<root><DOTADashboardBackgroundManager id="DashboardBackgroundManager" /></root>'


def ids(path):
    return {node.get("id") for node in ET.parse(path).getroot().iter() if node.get("id")}


def test_last_match_patch(tmp_path):
    source = tmp_path / "in.xml"
    source.write_text(VANILLA_XML, encoding="utf-8")
    out = tmp_path / "out.xml"
    patch_last_match_xml(source, out)
    found = ids(out)
    assert {"MovieBackground", "D2PCard", "D2PStats", "D2PNP", "D2PHeroButton", "ViewDetailsButton"} <= found
    text = out.read_text(encoding="utf-8")
    assert "BackgroundFadeOverlay" not in text
    assert 'vcss_c"' in text and "d2pfx_stats.vjs_c" in text


def test_language_labels(tmp_path):
    source = tmp_path / "in.xml"
    source.write_text(VANILLA_XML, encoding="utf-8")
    out = tmp_path / "out.xml"
    patch_last_match_xml(source, out, "ru")
    assert "Герой" in out.read_text(encoding="utf-8")


def test_missing_anchor_fails(tmp_path):
    source = tmp_path / "in.xml"
    source.write_text(VANILLA_XML.replace('id="DetailsContainer"', 'id="Other"'), encoding="utf-8")
    with pytest.raises(PatchError):
        patch_last_match_xml(source, tmp_path / "out.xml")


def test_double_patch_rejected(tmp_path):
    source = tmp_path / "in.xml"
    source.write_text(VANILLA_XML, encoding="utf-8")
    first = tmp_path / "once.xml"
    patch_last_match_xml(source, first)
    with pytest.raises(PatchError):
        patch_last_match_xml(first, tmp_path / "twice.xml")


def test_manager_override(tmp_path):
    source = tmp_path / "m.xml"
    source.write_text(MANAGER_XML, encoding="utf-8")
    out = tmp_path / "o.xml"
    patch_manager_xml(source, out)
    assert 'override-background="DOTADashboardBackgroundLastMatch"' in out.read_text()


def test_css_overlay_appended(tmp_path):
    source = tmp_path / "v.css"
    source.write_text("#BackgroundScene { width: 100%; }\n", encoding="utf-8")
    out = tmp_path / "o.css"
    patch_css(source, out)
    text = out.read_text(encoding="utf-8")
    assert text.startswith("#BackgroundScene") and "#D2PCard" in text

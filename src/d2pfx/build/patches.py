import re
import xml.etree.ElementTree as ET
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"

BLUR_MOVIE = '<MoviePanel id="D2PCardBlur" class="D2PBlurMovie" src="s2r://dota2pornfx/d2pfx_bg.webm" repeat="true" autoplay="onload" hittest="false" />'
BG_MOVIE = '<MoviePanel id="MovieBackground" src="s2r://dota2pornfx/d2pfx_bg.webm" repeat="true" autoplay="onload" />'
LABELS = {
    "en": {"hero": "Hero", "comm": "Communication", "behavior": "Behavior", "mmr": "MMR"},
    "ru": {"hero": "Герой", "comm": "Вежливость", "behavior": "Порядочность", "mmr": "MMR"},
}
HERO_BUTTON = '<TextButton id="D2PHeroButton" text="{hero}" onactivate="ToggleStyle( BackgroundScene, D2PHeroVisible )" />'
STATS_PANEL = """<Panel id="D2PStats" hittest="false" hittestchildren="false">
<Panel class="D2PStat" hittest="false"><Label class="D2PStatName" text="{comm}" /><Label id="D2PCommValue" class="D2PStatValue" text="—" /></Panel>
<Panel class="D2PStat" hittest="false"><Label class="D2PStatName" text="{behavior}" /><Label id="D2PBehaviorValue" class="D2PStatValue" text="—" /></Panel>
<Panel class="D2PStat" hittest="false"><Label class="D2PStatName" text="{mmr}" /><Label id="D2PMMRValue" class="D2PStatValue" text="—" /></Panel>
</Panel>"""
NP_PANEL = """<Panel id="D2PNP" hittest="false" hittestchildren="false">
<Image id="D2PNPImageA" class="D2PNPImage" hittest="false" />
<Image id="D2PNPImageB" class="D2PNPImage" hittest="false" />
</Panel>"""


class PatchError(Exception):
    pass


def frag(text):
    return ET.fromstring(text)


def find_id(root, element_id):
    for node in root.iter():
        if node.get("id") == element_id:
            return node
    raise PatchError(f"element not found in XML: id={element_id}")


def parent_map(root):
    return {child: parent for parent in root.iter() for child in parent}


def normalize_includes(root):
    for node in root.iter("include"):
        source = node.get("src", "")
        if re.search(r"\.(vcss|vjs|vts|vxml)$", source):
            node.set("src", source + "_c")


def write_xml(tree, path):
    normalize_includes(tree.getroot())
    ET.indent(tree, space="\t")
    tree.write(path, encoding="utf-8", xml_declaration=False)


def localized(template, lang):
    result = template
    for key, value in LABELS[lang].items():
        result = result.replace("{" + key + "}", value)
    return result


def patch_last_match_xml(src, dst, lang="en"):
    tree = ET.parse(src)
    root = tree.getroot()
    if any(node.get("id") == "D2PCard" for node in root.iter()):
        raise PatchError("dashboard_background_last_match.xml is already patched, a vanilla file is required")
    styles = root.find("styles")
    if styles is None:
        raise PatchError("dashboard_background_last_match.xml has no <styles>")
    scripts = root.find("scripts")
    if scripts is None:
        scripts = ET.Element("scripts")
        root.insert(list(root).index(styles) + 1, scripts)
    ET.SubElement(scripts, "include").set("src", "s2r://panorama/scripts/d2pfx_stats.vjs_c")
    last_match = root.find("DOTADashboardBackgroundLastMatch")
    if last_match is None:
        raise PatchError("root element DOTADashboardBackgroundLastMatch not found")
    last_match.insert(0, frag(BG_MOVIE))
    parents = parent_map(root)
    for node in list(root.iter()):
        if "BackgroundFadeOverlay" in (node.get("class") or "").split():
            parents[node].remove(node)
    details = find_id(root, "DetailsContainer")
    parents = parent_map(root)
    holder = parents[details]
    position = list(holder).index(details)
    holder.remove(details)
    card = frag('<Panel id="D2PCard" />')
    card.append(frag(BLUR_MOVIE))
    card.append(details)
    holder.insert(position, card)
    view_button = find_id(details, "ViewDetailsButton")
    inner = parent_map(details)
    button_holder = inner[view_button]
    button_position = list(button_holder).index(view_button)
    button_holder.remove(view_button)
    buttons = frag('<Panel id="D2PButtons" />')
    buttons.append(frag(localized(HERO_BUTTON, lang)))
    buttons.append(view_button)
    button_holder.insert(button_position, buttons)
    details.append(frag(localized(STATS_PANEL, lang)))
    details.append(frag(NP_PANEL))
    write_xml(tree, dst)


def patch_manager_xml(src, dst):
    tree = ET.parse(src)
    found = False
    for node in tree.getroot().iter("DOTADashboardBackgroundManager"):
        node.set("override-background", "DOTADashboardBackgroundLastMatch")
        found = True
    if not found:
        raise PatchError(f"{Path(src).name} has no DOTADashboardBackgroundManager")
    write_xml(tree, dst)


def patch_css(src, dst):
    vanilla = Path(src).read_text(encoding="utf-8").replace("\r\n", "\n")
    overlay = (ASSETS / "overlay.css").read_text(encoding="utf-8").replace("\r\n", "\n")
    if "#D2PCard" in vanilla:
        raise PatchError("dashboard_background_last_match.css is already patched, a vanilla file is required")
    Path(dst).write_text(vanilla.rstrip("\n") + "\n\n" + overlay, encoding="utf-8")

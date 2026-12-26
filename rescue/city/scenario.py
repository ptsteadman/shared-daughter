"""Change responder starts only. Use separate map copies, leaving the upstream checkout alone."""

import re
import shutil
import xml.etree.ElementTree as ET

# Development fixture selected from seed 3, frozen before testing further seeds.
SITES = [
    38819,
    38475,
    38624,
    38348,
    38631,
    42395,
    38274,
    38212,
    38237,
    39065,
    38380,
    38636,
]


def stage(source, folder):
    dest = folder / "map"
    shutil.copytree(source, dest)
    links = {}
    for area in ET.parse(dest / "map.gml").getroot().iter():
        if area.tag.split("}")[-1] in ("road", "building"):
            id = int(next(v for k, v in area.attrib.items() if k.endswith("}id")))
            links[id] = sorted(
                {
                    int(v)
                    for edge in area.iter()
                    for k, v in edge.attrib.items()
                    if k.endswith("}neighbour")
                }
            )
    scenario = dest / "scenario.xml"
    xml = scenario.read_text()
    roads = {
        int(a)
        for a in re.findall(r'<rcr:road gml:id="(\d+)"', (dest / "map.gml").read_text())
    }
    for role, hops in [("policeforce", 0), ("firebrigade", 4), ("ambulanceteam", 5)]:
        starts = []
        for site in SITES:
            layer = set(links[site]) & roads
            seen = set()
            for _ in range(hops):
                seen |= layer
                layer = {v for k in layer for v in links[k] if v in roads} - seen
            starts.append(min(layer))
        it = iter(starts)
        xml, n = re.subn(
            f'<scenario:{role} scenario:location="([0-9]+)"',
            lambda m, it=it: m[0].replace(m[1], str(next(it))),
            xml,
        )
        assert n == 12
    scenario.write_text(xml)
    return dest

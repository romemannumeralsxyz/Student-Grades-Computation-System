"""Curriculum data: which subjects appear on each page.

This module only holds data (subject names and which grading policy each one
uses). The grading rules themselves live in calculators.py.
"""

# (name, policy, group)
JHS_SUBJECTS = [
    ("English", "regular", ""),
    ("Filipino", "regular", ""),
    ("Mathematics", "regular", ""),
    ("Science", "regular", ""),
    ("Araling Panlipunan", "regular", ""),
    ("Values Education", "regular", ""),
    ("Music", "skills", "MAPEH"),
    ("Arts", "skills", "MAPEH"),
    ("Physical Education", "skills", "MAPEH"),
    ("Health", "skills", "MAPEH"),
    ("TLE (Technology and Livelihood Education)", "skills", ""),
]

EC_MK = "Effective Communication / Mabisang Komunikasyon"
SHS_CORE = [
    ("Effective Communication", "regular", EC_MK),
    ("Mabisang Komunikasyon", "regular", EC_MK),
    ("General Mathematics", "regular", ""),
    ("General Science", "regular", ""),
    ("Life and Career Skills", "regular", ""),
    ("Pag-aaral ng Kasaysayan at Lipunang Pilipino", "regular", ""),
]

# (cluster, scope, [(elective, policy), ...]) scope: "acad" or "techpro"
ELECTIVE_CLUSTERS = [
    ("Arts, Social Sciences, and Humanities", "acad", [
        ("Creative Writing", "regular"), ("Creative Nonfiction", "regular"),
        ("Philippine Politics and Governance", "regular"),
        ("Introduction to the Philosophy of the Human Person", "regular"),
        ("Disciplines and Ideas in the Social Sciences", "regular"),
        ("Introduction to World Religions and Belief Systems", "regular"),
        ("Media and Information Literacy", "regular"),
        ("Contemporary Philippine Arts from the Regions", "regular"),
        ("Visual Arts", "skills"), ("Music", "skills"),
        ("Theater", "skills"), ("Dance", "skills"),
    ]),
    ("Science, Technology, Engineering, and Mathematics", "acad", [
        ("Pre-Calculus", "regular"), ("Basic Calculus", "regular"),
        ("General Biology", "regular"), ("General Chemistry", "regular"),
        ("General Physics", "regular"), ("Earth and Life Science", "regular"),
        ("Statistics and Probability", "regular"), ("Computer Programming", "regular"),
    ]),
    ("Sports, Health, and Wellness", "acad", [
        ("Exercise and Sports Programming", "skills"), ("Sports Coaching", "skills"),
        ("Physical Education and Health", "skills"), ("Fitness and Wellness", "skills"),
    ]),
    ("Business and Entrepreneurship", "acad", [
        ("Fundamentals of Accountancy", "regular"), ("Business Mathematics", "regular"),
        ("Organization and Management", "regular"), ("Entrepreneurship", "regular"),
        ("Business Finance", "regular"), ("Applied Economics", "regular"),
    ]),
    ("Field Experience", "acad", [("Field Experience / Exposure", "exposure")]),
    ("Research and Design", "acad", [
        ("Research Elective", "research"), ("Design and Innovation", "research"),
    ]),
    ("Aesthetic, Wellness, and Human Care", "techpro", [
        ("Hairdressing", "techpro"), ("Beauty Care", "techpro"),
        ("Massage Therapy", "techpro"), ("Caregiving", "techpro"),
    ]),
    ("Agri-Fishery Business and Food Innovation", "techpro", [
        ("Crop Production", "techpro"), ("Animal Production", "techpro"),
        ("Aquaculture", "techpro"), ("Food Processing", "techpro"),
    ]),
    ("Artisanry and Creative Enterprise", "techpro", [
        ("Handicrafts", "techpro"), ("Fashion Design", "techpro"), ("Dressmaking", "techpro"),
    ]),
    ("Automotive and Small Engine Technologies", "techpro", [
        ("Automotive Servicing", "techpro"), ("Small Engine Servicing", "techpro"),
        ("Driving", "techpro"),
    ]),
    ("Construction and Building Technologies", "techpro", [
        ("Carpentry", "techpro"), ("Masonry", "techpro"),
        ("Plumbing", "techpro"), ("Tile Setting", "techpro"),
    ]),
    ("Creative Arts and Design Technologies", "techpro", [
        ("Animation", "techpro"), ("Illustration", "techpro"),
        ("Photography", "techpro"), ("Visual Graphics", "techpro"),
    ]),
    ("Hospitality and Tourism", "techpro", [
        ("Cookery", "techpro"), ("Bread and Pastry Production", "techpro"),
        ("Food and Beverage Services", "techpro"), ("Housekeeping", "techpro"),
        ("Tourism Services", "techpro"),
    ]),
    ("Industrial Technologies", "techpro", [
        ("Electrical Installation and Maintenance", "techpro"), ("Welding", "techpro"),
        ("Electronics", "techpro"), ("Refrigeration and Air Conditioning", "techpro"),
    ]),
    ("ICT Support and Computer Programming Technologies", "techpro", [
        ("Computer Systems Servicing", "techpro"), ("Programming", "techpro"),
        ("Web Development", "techpro"), ("Cybersecurity", "techpro"),
    ]),
    ("Maritime Transport", "techpro", [
        ("Deck Watchkeeping", "techpro"), ("Engine Watchkeeping", "techpro"),
        ("Seafarer Basics", "techpro"),
    ]),
    ("Work Immersion", "techpro", [("Work Immersion", "immersion")]),
]

TRACKS = {"acad": "Academic", "techpro": "Tech Pro"}
GRADE_LEVELS = (11, 12)


def elective_options(track):
    """Dropdown data: the chosen track's clusters first, the other track after."""
    own, other = [], []
    for cluster, scope, items in ELECTIVE_CLUSTERS:
        entry = {
            "label": cluster,
            "scope": "track" if scope == track else "other",
            "items": [{"name": n, "policy": p} for n, p in items],
        }
        (own if scope == track else other).append(entry)
    return own + other


def _row(index, name, policy, group="", terms=(True, True, True), slot="", removable=False):
    return {
        "id": f"r{index}",
        "name": name,
        "policy": policy,
        "group": group,
        "terms": list(terms),
        "slot": slot,
        "removable": removable,
    }


def build_layout(level, track=None):
    """The starting rows for a page. The browser adds or removes rows after that."""
    rows = []
    if level == "jhs":
        for name, policy, group in JHS_SUBJECTS:
            rows.append(_row(len(rows) + 1, name, policy, group))
        return rows

    for name, policy, group in SHS_CORE:
        rows.append(_row(len(rows) + 1, name, policy, group))

    if track == "acad":
        # Each academic elective runs in one term only (T1, T2 or T3).
        for i in range(3):
            terms = [j == i for j in range(3)]
            rows.append(
                _row(len(rows) + 1, "", "regular", terms=terms,
                     slot=f"Academic Elective {i + 1}")
            )
    else:
        rows.append(
            _row(len(rows) + 1, "", "techpro", slot="TechPro Elective 1")
        )
    return rows

# -*- coding: utf-8 -*-
"""
Magyar TV-szolgáltatók legnagyobb alapcsomagjainak gépi összehasonlítása (2026)
- Telekom: Telekom TV M / Telekom TV L (Telekom TV_M_202603 / L_202603)
- One:     TV Family 2026 (One TV / DVB-C, helyi csatornák nélkül)
- SWEET.TV: L csomag (TV-csatornák, VOD nélkül, FAST külön jelölve)

Kimenetek:
- raw_channels.json
- fuzzy_matches.log
- csatorna_diff.md
- csatorna_osszehasonlitas.html
"""

from __future__ import annotations

import difflib
import html
import json
import os
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pymupdf

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


# ==============================================================================
# 1. NYERS ADATOK KINYERÉSE (PDF + böngészett webes összehasonlító táblázat)
# ==============================================================================

def extract_telekom_raw() -> List[Dict]:
    """
    Telekom Lakossági ÁSZF 2/d függelék (2026.11.01. és 2026.11.10.),
    1.1.6. szekció: Telekom TV_M_202603 / Telekom TV_L_202603 táblázat.
    """
    pdf_path = DATA_DIR / "telekom_aszf_202612.pdf"
    doc = pymupdf.open(str(pdf_path))
    rows: List[Dict] = []

    for pno in range(24, 29):  # oldalak 25..29 (0-indexelt)
        tabs = doc[pno].find_tables()
        for t in tabs.tables:
            for r in t.extract():
                txt = " ".join(str(c).replace("\n", " ").strip() for c in r if c)
                if "Dorcel" in txt or "További kiegészítő" in txt:
                    return rows
                sorsz = str(r[0]).replace("\n", " ").strip() if r[0] else ""
                csat = str(r[1]).replace("\n", " ").strip() if len(r) > 1 and r[1] else ""
                go = str(r[2]).replace("\n", " ").strip() if len(r) > 2 and r[2] else ""
                if not csat or csat == "Csatorna":
                    continue
                # PDF sortörésből átszivárgott töredékek tisztítása
                csat = re.sub(r"^(TV k HD\)|k TV k HD\)|HD\))\s*", "", csat).strip()
                rows.append({
                    "page": pno + 1,
                    "pos": sorsz,
                    "raw_name": csat,
                    "tv_go": bool(go),
                    "iptv_only": bool(re.search(r"(?<!\*)\*\*(?!\*)", csat)),
                })
    return rows


# One TV Family 2026 (one_dvbc_202609.pdf — 109 digitális csatorna, ebből 65 HD)
ONE_TV_FAMILY_RAW: List[Dict] = [
    # Közszolgálati csatornák (6)
    {"pos": "2", "raw_name": "M1 HD", "category": "Közszolgálati"},
    {"pos": "4", "raw_name": "M2 HD/Petőfi TV HD", "category": "Közszolgálati"},
    {"pos": "6", "raw_name": "Duna HD", "category": "Közszolgálati"},
    {"pos": "8", "raw_name": "M4 Sport HD", "category": "Sport"},
    {"pos": "10", "raw_name": "Duna World HD/M4 Sport+ HD", "category": "Közszolgálati"},
    {"pos": "12", "raw_name": "M5 HD", "category": "Közszolgálati"},
    # Közösségi csatornák (3)
    {"pos": "552", "raw_name": "Pax Televízió", "category": "Közösségi/Vallási"},
    {"pos": "553", "raw_name": "EWTN", "category": "Közösségi/Vallási"},
    {"pos": "556", "raw_name": "Heti TV", "category": "Közösségi/Vallási"},
    # Filmek, sorozatok, szórakoztató műsorok (36)
    {"pos": "23", "raw_name": "TV4 HD", "category": "Film"},
    {"pos": "32", "raw_name": "RTL HD", "category": "Általános"},
    {"pos": "34", "raw_name": "TV2 HD", "category": "Általános"},
    {"pos": "36", "raw_name": "VIASAT3 HD", "category": "Film"},
    {"pos": "37", "raw_name": "VIASAT6", "category": "Film"},
    {"pos": "39", "raw_name": "SuperTV2 HD", "category": "Általános"},
    {"pos": "41", "raw_name": "Moziverzum HD", "category": "Film"},
    {"pos": "42", "raw_name": "RTL KETTŐ HD", "category": "Általános"},
    {"pos": "43", "raw_name": "Film+ HD", "category": "Film"},
    {"pos": "44", "raw_name": "Mozi+ HD", "category": "Film"},
    {"pos": "45", "raw_name": "Moziklub", "category": "Film"},
    {"pos": "46", "raw_name": "Cool HD", "category": "Film"},
    {"pos": "48", "raw_name": "Sorozat+", "category": "Film"},
    {"pos": "49", "raw_name": "RTL Gold", "category": "Film"},
    {"pos": "50", "raw_name": "AXN HD", "category": "Film"},
    {"pos": "52", "raw_name": "AXN Crime", "category": "Film"},
    {"pos": "53", "raw_name": "VIASAT2", "category": "Film"},
    {"pos": "54", "raw_name": "Jocky TV", "category": "Film"},
    {"pos": "55", "raw_name": "Izaura TV", "category": "Film"},
    {"pos": "61", "raw_name": "PRIME HD", "category": "Film"},
    {"pos": "63", "raw_name": "Story4 HD", "category": "Film"},
    {"pos": "65", "raw_name": "Film Mánia HD", "category": "Film"},
    {"pos": "66", "raw_name": "Film Cafe HD", "category": "Film"},
    {"pos": "68", "raw_name": "RTL HÁROM HD", "category": "Film"},
    {"pos": "69", "raw_name": "AMC HD", "category": "Film"},
    {"pos": "76", "raw_name": "TV2 Comedy", "category": "Film"},
    {"pos": "77", "raw_name": "FILMBOX+ One HD", "category": "Film"},
    {"pos": "78", "raw_name": "Magyar Mozi TV", "category": "Film"},
    {"pos": "79", "raw_name": "Sorozatklub", "category": "Film"},
    {"pos": "80", "raw_name": "CANAL+ Action HD", "category": "Film"},
    {"pos": "82", "raw_name": "Max4", "category": "Film"},
    {"pos": "84", "raw_name": "Galaxy4 HD", "category": "Film"},
    {"pos": "85", "raw_name": "Viasat Epic Drama HD", "category": "Film"},
    {"pos": "86", "raw_name": "Film4 HD", "category": "Film"},
    {"pos": "88", "raw_name": "ATV Extra HD", "category": "Általános"},
    {"pos": "225", "raw_name": "Life TV HD", "category": "Életmód"},
    # Hír- és magazinműsorok (3)
    {"pos": "91", "raw_name": "ATV HD", "category": "Hírek"},
    {"pos": "93", "raw_name": "Hír TV HD", "category": "Hírek"},
    {"pos": "94", "raw_name": "Euronews HD", "category": "Hírek"},
    # Sportcsatornák (9)
    {"pos": "151", "raw_name": "Spíler1 TV HD", "category": "Sport"},
    {"pos": "152", "raw_name": "Sport1 HD", "category": "Sport"},
    {"pos": "153", "raw_name": "Spíler2 TV HD", "category": "Sport"},
    {"pos": "154", "raw_name": "Sport2 HD", "category": "Sport"},
    {"pos": "156", "raw_name": "Eurosport 1 HD", "category": "Sport"},
    {"pos": "158", "raw_name": "Eurosport 2 HD", "category": "Sport"},
    {"pos": "162", "raw_name": "Fishing & Hunting HD", "category": "Sport"},
    {"pos": "165", "raw_name": "Arena4 HD", "category": "Sport"},
    {"pos": "166", "raw_name": "Match4 HD", "category": "Sport"},
    # Ismeretterjesztő és életmódcsatornák (23)
    {"pos": "202", "raw_name": "Spektrum HD", "category": "Ismeretterjesztő"},
    {"pos": "204", "raw_name": "BBC Earth HD", "category": "Ismeretterjesztő"},
    {"pos": "205", "raw_name": "National Geographic HD", "category": "Ismeretterjesztő"},
    {"pos": "206", "raw_name": "Nat Geo Wild HD", "category": "Ismeretterjesztő"},
    {"pos": "207", "raw_name": "Discovery Channel HD", "category": "Ismeretterjesztő"},
    {"pos": "210", "raw_name": "Animal Planet HD", "category": "Ismeretterjesztő"},
    {"pos": "212", "raw_name": "HGTV HD", "category": "Ismeretterjesztő"},
    {"pos": "213", "raw_name": "RTL OTTHON HD", "category": "Ismeretterjesztő"},
    {"pos": "214", "raw_name": "TLC", "category": "Ismeretterjesztő"},
    {"pos": "215", "raw_name": "ID HD", "category": "Ismeretterjesztő"},
    {"pos": "216", "raw_name": "History Channel HD", "category": "Ismeretterjesztő"},
    {"pos": "217", "raw_name": "Ozone TV HD", "category": "Ismeretterjesztő"},
    {"pos": "218", "raw_name": "Fashion TV", "category": "Életmód"},
    {"pos": "220", "raw_name": "Viasat Explore HD", "category": "Ismeretterjesztő"},
    {"pos": "221", "raw_name": "Viasat History HD", "category": "Ismeretterjesztő"},
    {"pos": "222", "raw_name": "Viasat Nature HD", "category": "Ismeretterjesztő"},
    {"pos": "223", "raw_name": "Travel Channel HD", "category": "Ismeretterjesztő"},
    {"pos": "251", "raw_name": "TV Paprika HD", "category": "Gasztronómia"},
    {"pos": "252", "raw_name": "Spektrum Home HD", "category": "Ismeretterjesztő"},
    {"pos": "254", "raw_name": "TV2 Séf", "category": "Gasztronómia"},
    {"pos": "255", "raw_name": "Food Network HD", "category": "Gasztronómia"},
    {"pos": "257", "raw_name": "FEM3", "category": "Életmód"},
    {"pos": "259", "raw_name": "Da Vinci", "category": "Ismeretterjesztő"},
    # Gyerekcsatornák (12)
    {"pos": "302", "raw_name": "Disney Channel", "category": "Gyerek"},
    {"pos": "303", "raw_name": "Duck TV", "category": "Gyerek"},
    {"pos": "304", "raw_name": "Nickelodeon", "category": "Gyerek"},
    {"pos": "306", "raw_name": "Nick Jr", "category": "Gyerek"},
    {"pos": "307", "raw_name": "Minimax", "category": "Gyerek"},
    {"pos": "308", "raw_name": "Cartoonito", "category": "Gyerek"},
    {"pos": "309", "raw_name": "Cartoon Network", "category": "Gyerek"},
    {"pos": "310", "raw_name": "Jim Jam", "category": "Gyerek"},
    {"pos": "311", "raw_name": "Baby TV", "category": "Gyerek"},
    {"pos": "312", "raw_name": "TV2 Kids", "category": "Gyerek"},
    {"pos": "313", "raw_name": "Nicktoons", "category": "Gyerek"},
    {"pos": "315", "raw_name": "Kölyökklub HD", "category": "Gyerek"},
    # Zene (6)
    {"pos": "351", "raw_name": "Mezzo HD", "category": "Zene"},
    {"pos": "353", "raw_name": "Muzsika TV", "category": "Zene"},
    {"pos": "354", "raw_name": "Zenebutik", "category": "Zene"},
    {"pos": "356", "raw_name": "MTV European", "category": "Zene"},
    {"pos": "360", "raw_name": "Sláger TV HD", "category": "Zene"},
    {"pos": "361", "raw_name": "Dikh TV HD", "category": "Zene"},
    # Idegennyelvű csatornák (11)
    {"pos": "401", "raw_name": "CNN International (angol)", "category": "Külföldi"},
    {"pos": "402", "raw_name": "BBC News (angol)", "category": "Külföldi"},
    {"pos": "404", "raw_name": "English Club HD (angol)", "category": "Külföldi"},
    {"pos": "405", "raw_name": "Al Jazeera English (angol)", "category": "Külföldi"},
    {"pos": "406", "raw_name": "TV5MONDE Europe (francia)", "category": "Külföldi"},
    {"pos": "407", "raw_name": "TVE (spanyol)", "category": "Külföldi"},
    {"pos": "408", "raw_name": "ZDF (német)", "category": "Külföldi"},
    {"pos": "410", "raw_name": "SAT.1 (német)", "category": "Külföldi"},
    {"pos": "413", "raw_name": "ORF2 (német)", "category": "Külföldi"},
    {"pos": "414", "raw_name": "Rai Uno (olasz)", "category": "Külföldi"},
    {"pos": "416", "raw_name": "CCTV 4 (kínai)", "category": "Külföldi"},
]


# SWEET.TV L csomag (sweet.tv/hu-hu/tariffs -> Hasonlítsa össze, 168 csatorna)
# Tuple: (raw_name, raw_category, is_hd, is_4k, is_fast)
SWEET_TV_L_RAW_TUPLES: List[Tuple[str, str, bool, bool, bool]] = [
    # 1. Nemzeti (9)
    ("M1 HD", "Nemzeti", True, False, False),
    ("M2 HD", "Nemzeti", True, False, False),
    ("DUNA TV HD", "Nemzeti", True, False, False),
    ("M4 SPORT HD", "Nemzeti", True, False, False),
    ("Cool TV HD", "Nemzeti", True, False, False),
    ("RTL HD", "Nemzeti", True, False, False),
    ("DUNA WORLD HD", "Nemzeti", True, False, False),
    ("M5 HD", "Nemzeti", True, False, False),
    ("TV2 HD", "Nemzeti", True, False, False),
    # 2. Film (44)
    ("Varázslatos Karácsony HD", "Film", True, False, True),
    ("Top Filmek HD", "Film", True, False, True),
    ("MEGA HIT HD", "Film", True, False, True),
    ("Premium Comedy HD", "Film", True, False, True),
    ("Horror Land HD", "Film", True, False, True),
    ("Premium Action HD", "Film", True, False, True),
    ("Premium Thriller HD", "Film", True, False, True),
    ("Premium Drama HD", "Film", True, False, True),
    ("Akció zóna HD", "Film", True, False, True),
    ("Romantikus Vígjáték HD", "Film", True, False, True),
    ("Crime TV HD", "Film", True, False, True),
    ("Vígjáték univerzum HD", "Film", True, False, True),
    ("Családi szórakozás HD", "Film", True, False, True),
    ("Sci-Fi & Fantasy HD", "Film", True, False, True),
    ("Kaland Plusz HD", "Film", True, False, True),
    ("Thriller idő HD", "Film", True, False, True),
    ("Romantikus Dráma HD", "Film", True, False, True),
    ("Valódi dráma HD", "Film", True, False, True),
    ("Sorozat+", "Film", False, False, False),
    ("RTL HÁROM HD", "Film", True, False, False),
    ("TV4 HD", "Film", True, False, False),
    ("Film Cafe HD", "Film", True, False, False),
    ("Story4 HD", "Film", True, False, False),
    ("Galaxy4 HD", "Film", True, False, False),
    ("Film4 HD", "Film", True, False, False),
    ("AMC HD", "Film", True, False, False),
    ("RTL Gold", "Film", False, False, False),
    ("Film+ HD", "Film", True, False, False),
    ("Viasat 3 HD", "Film", True, False, False),
    ("AXN HD", "Film", True, False, False),
    ("Film Mánia HD", "Film", True, False, False),
    ("AXN Crime HD", "Film", True, False, False),
    ("VIASAT 2", "Film", False, False, False),
    ("Viasat 6 HD", "Film", True, False, False),
    ("SUPER TV2 HD", "Film", True, False, False),
    ("IZAURA TV HD", "Film", True, False, False),
    ("MOZI+ HD", "Film", True, False, False),
    ("PRIME", "Film", False, False, False),
    ("TV2 Comedy", "Film", False, False, False),
    ("JOCKY TV", "Film", False, False, False),
    ("MOZIVERZUM HD", "Film", True, False, False),
    ("Mozi Klub", "Film", False, False, False),
    ("Sorozat Klub", "Film", False, False, False),
    ("Max4", "Film", False, False, False),
    # 3. Sport (13)
    ("Trace Sport Stars HD", "Sport", True, False, False),
    ("Unbeaten Channel HD", "Sport", True, False, True),
    ("A sport igaz története HD", "Sport", True, False, True),
    ("Sporthorgászat HD", "Sport", True, False, True),
    ("Cars&Stars HD", "Sport", True, False, True),
    ("Match4 HD", "Sport", True, False, False),
    ("Sport 1 HD", "Sport", True, False, False),
    ("Arena4 HD", "Sport", True, False, False),
    ("Eurosport 1 HD", "Sport", True, False, False),
    ("Eurosport 2 HD", "Sport", True, False, False),
    ("Sport 2 HD", "Sport", True, False, False),
    ("Spíler1 TV HD", "Sport", True, False, False),
    ("Spíler2 TV HD", "Sport", True, False, False),
    # 4. Ismeretterjesztő (35)
    ("Pure Nature HD", "Ismeretterjesztő", True, False, True),
    ("Gyilkosságok térképe HD", "Ismeretterjesztő", True, False, True),
    ("Politikatörténet HD", "Ismeretterjesztő", True, False, True),
    ("Elnökök és vezetők HD", "Ismeretterjesztő", True, False, True),
    ("Mítoszok és szörnyek HD", "Ismeretterjesztő", True, False, True),
    ("Történelmi személyek HD", "Ismeretterjesztő", True, False, True),
    ("Divattörténelem HD", "Ismeretterjesztő", True, False, True),
    ("Filmcsillagok HD", "Ismeretterjesztő", True, False, True),
    ("Elveszett műtárgyak nyomában HD", "Ismeretterjesztő", True, False, True),
    ("Monarchiák és dinasztiák HD", "Ismeretterjesztő", True, False, True),
    ("Mozilegendák HD", "Ismeretterjesztő", True, False, True),
    ("Hollywoodi történetek HD", "Ismeretterjesztő", True, False, True),
    ("Science & Innovation HD", "Ismeretterjesztő", True, False, True),
    ("Video killed the radio star HD", "Ismeretterjesztő", True, False, True),
    ("Az opera legendái HD", "Ismeretterjesztő", True, False, True),
    ("A világ személyiségei HD", "Ismeretterjesztő", True, False, True),
    ("Nat Geo Wild HD", "Ismeretterjesztő", True, False, False),
    ("Discovery HD", "Ismeretterjesztő", True, False, False),
    ("Travel Channel HD", "Ismeretterjesztő", True, False, False),
    ("Spektrum HD", "Ismeretterjesztő", True, False, False),
    ("Spektrum Home HD", "Ismeretterjesztő", True, False, False),
    ("Viasat Explore HD", "Ismeretterjesztő", True, False, False),
    ("Viasat History HD", "Ismeretterjesztő", True, False, False),
    ("Animal Planet HD", "Ismeretterjesztő", True, False, False),
    ("Investigation Discovery HD", "Ismeretterjesztő", True, False, False),
    ("TLC HD", "Ismeretterjesztő", True, False, False),
    ("Viasat Nature HD", "Ismeretterjesztő", True, False, False),
    ("National Geographic HD", "Ismeretterjesztő", True, False, False),
    ("FEM3", "Ismeretterjesztő", False, False, False),
    ("HGTV HD", "Ismeretterjesztő", True, False, False),
    ("BBC Earth HD", "Ismeretterjesztő", True, False, False),
    ("Ozone TV HD", "Ismeretterjesztő", True, False, False),
    ("Life TV HD", "Ismeretterjesztő", True, False, False),
    ("ATV Extra HD", "Ismeretterjesztő", True, False, False),
    ("RTL Otthon HD", "Ismeretterjesztő", True, False, False),
    # 5. Gyerek (24)
    ("Hupikék Törpikék HD", "Gyerek", True, False, True),
    ("A Mancs őrjárat HD", "Gyerek", True, False, True),
    ("SpongeBob SquarePants HD", "Gyerek", True, False, True),
    ("A Lármás család HD", "Gyerek", True, False, True),
    ("Tini Nindzsa Teknőcök HD", "Gyerek", True, False, True),
    ("Talking Tom Shorts HD", "Gyerek", True, False, True),
    ("Da Vinci: Dokik bevetésen HD", "Gyerek", True, False, True),
    ("Da Vinci: Fedezd fel a világot HD", "Gyerek", True, False, True),
    ("Da Vinci: Szórakoztató tanulás HD", "Gyerek", True, False, True),
    ("BABY SHARK TV HD", "Gyerek", True, False, True),
    ("Mattel Junior HD", "Gyerek", True, False, True),
    ("Cocobi TV. Song HD", "Gyerek", True, False, True),
    ("Cocobi TV. Fun Play HD", "Gyerek", True, False, True),
    ("Blip TV HD", "Gyerek", True, False, True),
    ("Magical Smile TV HD", "Gyerek", True, False, True),
    ("Minimax", "Gyerek", False, False, False),
    ("Cartoon Network HD", "Gyerek", True, False, False),
    ("Cartoonito HD", "Gyerek", True, False, False),
    ("Disney Channel", "Gyerek", False, False, False),
    ("JimJam", "Gyerek", False, False, False),
    ("TV2 KIDS", "Gyerek", False, False, False),
    ("Duck TV", "Gyerek", False, False, False),
    ("Baby TV HD", "Gyerek", True, False, False),
    ("Kölyök Klub HD", "Gyerek", True, False, False),
    # 6. Utazás (3)
    ("A világ rejtett oldala HD", "Ismeretterjesztő", True, False, True),
    ("Utazás & Kaland HD", "Ismeretterjesztő", True, False, True),
    ("Természetközelben HD", "Ismeretterjesztő", True, False, True),
    # 7. Gasztronómia (5)
    ("Men With The Pot HD", "Gasztronómia", True, False, True),
    ("Cooking with Byron Talbott HD", "Gasztronómia", True, False, True),
    ("TV Paprika HD", "Gasztronómia", True, False, False),
    ("Food Network HD", "Gasztronómia", True, False, False),
    ("TV2 SÉF", "Gasztronómia", False, False, False),
    # 8. Hírek (11)
    ("France 24 HD", "Külföldi", True, False, False),
    ("TVP World HD", "Külföldi", True, False, False),
    ("CNN HD", "Külföldi", True, False, False),
    ("BBC News HD", "Külföldi", True, False, False),
    ("Hír TV HD", "Hírek", True, False, False),
    ("ATV HD", "Hírek", True, False, False),
    ("France 24 English HD", "Külföldi", True, False, False),
    ("France 24 Arabic HD", "Külföldi", True, False, False),
    ("Euronews HD", "Hírek", True, False, False),
    ("TRT World HD", "Külföldi", True, False, False),
    ("Current Time HD", "Külföldi", True, False, False),
    # 9. Zene (12)
    ("Trace Urban HD", "Zene", True, False, False),
    ("Trace UK HD", "Zene", True, False, False),
    ("Trace Brasil HD", "Zene", True, False, False),
    ("Trace Latina HD", "Zene", True, False, False),
    ("London Élőzene HD", "Zene", True, False, True),
    ("Élő Popkoncertek HD", "Zene", True, False, True),
    ("Muzsika TV", "Zene", False, False, False),
    ("Deluxe Music", "Zene", False, False, False),
    ("Šláger Muzika HD", "Külföldi", True, False, False),
    ("Šláger Originál HD", "Külföldi", True, False, False),
    ("Šláger Premium HD", "Külföldi", True, False, False),
    ("ZENEBUTIK", "Zene", False, False, False),
    # 10. Ultra HD (2)
    ("Fireplace 4K", "Életmód", False, True, True),
    ("Aquarium 4K", "Életmód", False, True, True),
    # 11. Egyéb (1)
    ("TV Romana", "Külföldi", True, False, False),  # hd-csatornak-hu oldalon szerepel
    # 12. HD csatornák (9)
    ("Bűnügyi nyomozás HD", "Film", True, False, True),
    ("Az ismerős gonosz HD", "Ismeretterjesztő", True, False, True),
    ("Bűnös Miami HD", "Film", True, False, True),
    ("Pénzjátszma HD", "Film", True, False, True),
    ("Brazzers HD", "Felnőtt", True, False, False),
    ("PureBabes TV HD", "Felnőtt", True, False, False),
    ("Reality Kings HD", "Felnőtt", True, False, False),
    ("RTL KETTŐ HD", "Általános", True, False, False),
    ("Viasat Epic Drama HD", "Film", True, False, False),
]


# ==============================================================================
# 2. NORMALIZÁLÁS ÉS ALIAS MAP
# ==============================================================================

def strip_accents(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)
    )


def clean_name_for_match(name: str) -> str:
    """Alapvető tisztítás: megjegyzések, HD/TV/Channel utótagok levágása."""
    s = name.strip()
    # Zárójeles megjegyzések levágása (pl. "(angol)", "(2026.11.10-től...)", vagy lezáratlan PDF sortöréses "(")
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"\(.*$", "", s)
    # Csillagok levágása (**, ***)
    s = s.replace("*", "")
    # Többes szóközök
    s = re.sub(r"\s+", " ", s).strip()
    # Kisbetűs, ékezetmentes kulcs
    k = strip_accents(s).lower()
    # Gyakori zajok levágása a végéről/összehasonlításhoz
    k = re.sub(r"\b(hd|4k|uhd|sd|tv|channel|televizio)\b", " ", k)
    k = k.replace("&", " and ")
    k = re.sub(r"[^a-z0-9+]+", " ", k)
    k = re.sub(r"\s+", " ", k).strip()
    return k


# Kanonikus megjelenítési név -> elfogadott nyers kulcsok (kisbetűs, ékezetmentes, alap tisztítás után)
# Megjegyzés: Direkt szigorú, dokumentált alias térkép.
ALIAS_TO_CANONICAL: Dict[str, str] = {
    # Közszolgálati
    "m1": "M1",
    "m2": "M2 / Petőfi TV",
    "m2 petofi": "M2 / Petőfi TV",
    "m2 hd petofi": "M2 / Petőfi TV",
    "m2 petofi tv": "M2 / Petőfi TV",
    "duna": "Duna",
    "m4 sport": "M4 Sport",
    "duna world": "Duna World / M4 Sport+",
    "duna world m4 sport+": "Duna World / M4 Sport+",
    "duna world hd m4 sport+": "Duna World / M4 Sport+",
    "m5": "M5",
    # Általános / Kereskedelmi
    "tv2": "TV2",
    "rtl": "RTL",
    "rtl ketto": "RTL Kettő",
    "rtl2": "RTL Kettő",
    "rtl 2": "RTL Kettő",
    "rtl ii": "RTL Kettő",
    "rtl harom": "RTL Három",
    "rtl 3": "RTL Három",
    "rtl iii": "RTL Három",
    "super tv2": "SuperTV2",
    "supertv2": "SuperTV2",
    "cool": "Cool TV",
    "atv": "ATV",
    "atv extra": "ATV Extra",
    "atv spirit": "ATV Extra",
    # Film & Sorozat
    "viasat3": "VIASAT3",
    "viasat 3": "VIASAT3",
    "viasat6": "VIASAT6",
    "viasat 6": "VIASAT6",
    "viasat2": "VIASAT2",
    "viasat 2": "VIASAT2",
    "viasat epic drama": "Viasat Epic Drama",
    "epic drama": "Viasat Epic Drama",
    "film+": "Film+",
    "mozi+": "Mozi+",
    "moziklub": "Moziklub",
    "mozi klub": "Moziklub",
    "sorozat+": "Sorozat+",
    "sorozatklub": "Sorozatklub",
    "sorozat klub": "Sorozatklub",
    "film cafe": "Film Café",
    "film mania": "Film Mánia",
    "film4": "Film4",
    "story4": "Story4",
    "tv4": "TV4",
    "galaxy4": "Galaxy4",
    "max4": "Max4",
    "prime": "PRIME",
    "amc": "AMC",
    "axn": "AXN",
    "axn crime": "AXN Crime",
    "rtl gold": "RTL Gold",
    "izaura": "Izaura TV",
    "jocky": "Jocky TV",
    "moziverzum": "Moziverzum",
    "magyar mozi": "Magyar Mozi TV",
    "tv2 comedy": "TV2 Comedy",
    "filmklub": "FilmKlub",
    "filmbox+one": "FilmBox+ One",
    "filmbox+ one": "FilmBox+ One",
    "filmbox one": "FilmBox+ One",
    "filmbox+love and crime": "FilmBox+ Love&Crime",
    "filmbox+comedy": "FilmBox+ Comedy",
    "filmbox+emotion": "FilmBox+ Emotion",
    "canal+ action": "CANAL+ Action",
    # Sport
    "sport1": "Sport1",
    "sport 1": "Sport1",
    "sport2": "Sport2",
    "sport 2": "Sport2",
    "spiler1": "Spíler1 TV",
    "spiler 1": "Spíler1 TV",
    "spiler2": "Spíler2 TV",
    "spiler 2": "Spíler2 TV",
    "eurosport1": "Eurosport 1",
    "eurosport 1": "Eurosport 1",
    "eurosport2": "Eurosport 2",
    "eurosport 2": "Eurosport 2",
    "arena4": "Arena4",
    "match4": "Match4",
    "fishing and hunting": "The Fishing & Hunting Channel",
    "the fishing and hunting": "The Fishing & Hunting Channel",
    "telekom good game": "Telekom Good Game",
    # Ismeretterjesztő / Életmód / Gasztronómia
    "national geographic": "National Geographic",
    "nat geo": "National Geographic",
    "national geographic wild": "Nat Geo Wild",
    "nat geo wild": "Nat Geo Wild",
    "discovery": "Discovery Channel",
    "id": "Investigation Discovery (ID)",
    "investigation discovery": "Investigation Discovery (ID)",
    "history": "HISTORY",
    "bbc earth": "BBC Earth",
    "animal planet": "Animal Planet",
    "spektrum": "Spektrum",
    "spektrum home": "Spektrum Home",
    "travel": "Travel Channel",
    "travelxp": "Travelxp",
    "tlc": "TLC",
    "hgtv": "HGTV",
    "viasat explore": "Viasat Explore",
    "viasat history": "Viasat History",
    "viasat nature": "Viasat Nature",
    "ozone": "Ozone TV",
    "ozonetv": "Ozone TV",
    "life": "Life TV",
    "lifetv": "Life TV",
    "rtl otthon": "RTL Otthon",
    "da vinci": "Da Vinci",
    "paprika": "TV Paprika",
    "tv2 sef": "TV2 Séf",
    "food network": "Food Network",
    "foodnetwork": "Food Network",
    # 2026. március 8-án a TV2 Klub visszavette a FEM3 nevet!
    "fem3": "FEM3 (volt TV2 Klub)",
    "tv2 klub": "FEM3 (volt TV2 Klub)",
    "fit": "Fit HD",
    "fashion": "Fashion TV",
    "kanape": "Kanapé TV",
    # Gyerek
    "minimax": "Minimax",
    "jimjam": "JimJam",
    "jim jam": "JimJam",
    "nickeodeon": "Nickelodeon",  # Telekom ÁSZF elírás!
    "nickelodeon": "Nickelodeon",
    "nick jr": "Nick Jr.",
    "nicktoons": "Nicktoons",
    "disney": "Disney Channel",
    "cartoonito": "Cartoonito",
    "cartoon network": "Cartoon Network",
    "tv2 kids": "TV2 Kids",
    "duck": "Duck TV",
    "baby": "Baby TV",
    "kolyokklub": "Kölyökklub",
    "kolyok klub": "Kölyökklub",
    # Hírek / Közösségi / Vallási
    "hir": "Hír TV",
    "euronews": "Euronews",
    "ewtn": "EWTN",
    "pax": "Pax TV",
    "heti": "Heti TV",
    "d1": "D1 TV",
    "apostol": "Apostol TV",
    "neshama": "Neshama TV",
    # Zene
    "muzsika": "Muzsika TV",
    "slager": "Sláger TV",
    "zenebutik": "Zenebutik",
    "dikh": "Dikh TV",
    "mezzo": "Mezzo",
    "mtv": "MTV European",
    "mtv european": "MTV European",
    "jazz": "Jazz TV",
    "stingray classica": "Stingray Classica",
    "deluxe music": "Deluxe Music",
    # Külföldi (FIGYELEM: a cseh/szlovák Šláger csatornák nem azonosak a magyar Sláger TV-vel!)
    "cnn": "CNN International",
    "cnn international": "CNN International",
    "bbc news": "BBC News",
    "english club": "English Club TV",
    "al jazeera english": "Al Jazeera English",
    "tv5monde europe": "TV5MONDE Europe",
    "tve": "TVE",
    "zdf": "ZDF",
    "sat 1": "SAT.1",
    "orf2": "ORF2",
    "rai uno": "Rai Uno",
    "cctv 4": "CCTV 4",
    "france 24": "France 24",
    "france 24 english": "France 24 English",
    "france 24 arabic": "France 24 Arabic",
    "tvp world": "TVP World",
    "trt world": "TRT World",
    "current time": "Current Time",
    "slager muzika": "Šláger Muzika (CZ/SK)",
    "slager original": "Šláger Originál (CZ/SK)",
    "slager premium": "Šláger Premium (CZ/SK)",
    "tv romana": "TV Romana",
}


# Kategória térkép (egységesített magyar kategóriák)
CANONICAL_CATEGORY: Dict[str, str] = {
    "M1": "Közszolgálati",
    "M2 / Petőfi TV": "Közszolgálati",
    "Duna": "Közszolgálati",
    "Duna World / M4 Sport+": "Közszolgálati",
    "M5": "Közszolgálati",
    "M4 Sport": "Sport",
    "RTL": "Általános",
    "TV2": "Általános",
    "RTL Kettő": "Általános",
    "SuperTV2": "Általános",
    "ATV Extra": "Általános",
    "Cool TV": "Film",
    "RTL Három": "Film",
    "VIASAT3": "Film",
    "VIASAT6": "Film",
    "VIASAT2": "Film",
    "Viasat Epic Drama": "Film",
    "Film+": "Film",
    "Mozi+": "Film",
    "Moziklub": "Film",
    "Sorozat+": "Film",
    "Sorozatklub": "Film",
    "Film Café": "Film",
    "Film Mánia": "Film",
    "Film4": "Film",
    "Story4": "Film",
    "TV4": "Film",
    "Galaxy4": "Film",
    "Max4": "Film",
    "PRIME": "Film",
    "AMC": "Film",
    "AXN": "Film",
    "AXN Crime": "Film",
    "RTL Gold": "Film",
    "Izaura TV": "Film",
    "Jocky TV": "Film",
    "Moziverzum": "Film",
    "Magyar Mozi TV": "Film",
    "TV2 Comedy": "Film",
    "FilmKlub": "Film",
    "FilmBox+ One": "Film",
    "FilmBox+ Love&Crime": "Film",
    "FilmBox+ Comedy": "Film",
    "FilmBox+ Emotion": "Film",
    "CANAL+ Action": "Film",
    "Sport1": "Sport",
    "Sport2": "Sport",
    "Spíler1 TV": "Sport",
    "Spíler2 TV": "Sport",
    "Eurosport 1": "Sport",
    "Eurosport 2": "Sport",
    "Arena4": "Sport",
    "Match4": "Sport",
    "The Fishing & Hunting Channel": "Sport",
    "Telekom Good Game": "Sport",
    "Trace Sport Stars": "Sport",
    "National Geographic": "Ismeretterjesztő",
    "Nat Geo Wild": "Ismeretterjesztő",
    "Discovery Channel": "Ismeretterjesztő",
    "Investigation Discovery (ID)": "Ismeretterjesztő",
    "HISTORY": "Ismeretterjesztő",
    "BBC Earth": "Ismeretterjesztő",
    "Animal Planet": "Ismeretterjesztő",
    "Spektrum": "Ismeretterjesztő",
    "Spektrum Home": "Ismeretterjesztő",
    "Travel Channel": "Ismeretterjesztő",
    "Travelxp": "Ismeretterjesztő",
    "TLC": "Ismeretterjesztő",
    "HGTV": "Ismeretterjesztő",
    "Viasat Explore": "Ismeretterjesztő",
    "Viasat History": "Ismeretterjesztő",
    "Viasat Nature": "Ismeretterjesztő",
    "Ozone TV": "Ismeretterjesztő",
    "Da Vinci": "Ismeretterjesztő",
    "RTL Otthon": "Ismeretterjesztő",
    "TV Paprika": "Gasztronómia",
    "TV2 Séf": "Gasztronómia",
    "Food Network": "Gasztronómia",
    "Life TV": "Életmód",
    "FEM3 (volt TV2 Klub)": "Életmód",
    "Fit HD": "Életmód",
    "Fashion TV": "Életmód",
    "Kanapé TV": "Életmód",
    "Minimax": "Gyerek",
    "JimJam": "Gyerek",
    "Nickelodeon": "Gyerek",
    "Nick Jr.": "Gyerek",
    "Nicktoons": "Gyerek",
    "Disney Channel": "Gyerek",
    "Cartoonito": "Gyerek",
    "Cartoon Network": "Gyerek",
    "TV2 Kids": "Gyerek",
    "Duck TV": "Gyerek",
    "Baby TV": "Gyerek",
    "Kölyökklub": "Gyerek",
    "ATV": "Hírek",
    "Hír TV": "Hírek",
    "Euronews": "Hírek",
    "EWTN": "Közösségi/Vallási",
    "Pax TV": "Közösségi/Vallási",
    "Heti TV": "Közösségi/Vallási",
    "D1 TV": "Közösségi/Vallási",
    "Apostol TV": "Közösségi/Vallási",
    "Neshama TV": "Közösségi/Vallási",
    "Muzsika TV": "Zene",
    "Sláger TV": "Zene",
    "Zenebutik": "Zene",
    "Dikh TV": "Zene",
    "Mezzo": "Zene",
    "MTV European": "Zene",
    "Jazz TV": "Zene",
    "Stingray Classica": "Zene",
    "Deluxe Music": "Zene",
    "Trace Urban": "Zene",
    "Trace UK": "Zene",
    "Trace Brasil": "Zene",
    "Trace Latina": "Zene",
    "CNN International": "Külföldi",
    "BBC News": "Külföldi",
    "English Club TV": "Külföldi",
    "Al Jazeera English": "Külföldi",
    "TV5MONDE Europe": "Külföldi",
    "TVE": "Külföldi",
    "ZDF": "Külföldi",
    "SAT.1": "Külföldi",
    "ORF2": "Külföldi",
    "Rai Uno": "Külföldi",
    "CCTV 4": "Külföldi",
    "France 24": "Külföldi",
    "France 24 English": "Külföldi",
    "France 24 Arabic": "Külföldi",
    "TVP World": "Külföldi",
    "TRT World": "Külföldi",
    "Current Time": "Külföldi",
    "Šláger Muzika (CZ/SK)": "Külföldi",
    "Šláger Originál (CZ/SK)": "Külföldi",
    "Šláger Premium (CZ/SK)": "Külföldi",
    "TV Romana": "Külföldi",
    "Brazzers": "Felnőtt",
    "PureBabes TV": "Felnőtt",
    "Reality Kings": "Felnőtt",
}


def resolve_canonical(raw_name: str, fallback_cat: str) -> Tuple[str, bool, bool, str]:
    """Visszaad: (canonical_name, is_hd, is_4k, match_key)."""
    is_4k = bool(re.search(r"\b4k\b|\buhd\b", raw_name, re.I))
    is_hd = bool(re.search(r"\bhd\b", raw_name, re.I)) and not is_4k
    key = clean_name_for_match(raw_name)

    # Különleges eset: cseh/szlovák "Šláger" vs magyar "Sláger TV"
    if raw_name.strip().startswith("Šláger") or "šláger" in raw_name.lower():
        if "muzika" in key:
            return "Šláger Muzika (CZ/SK)", is_hd, is_4k, "slager muzika"
        if "original" in key:
            return "Šláger Originál (CZ/SK)", is_hd, is_4k, "slager original"
        if "premium" in key:
            return "Šláger Premium (CZ/SK)", is_hd, is_4k, "slager premium"

    if key in ALIAS_TO_CANONICAL:
        return ALIAS_TO_CANONICAL[key], is_hd, is_4k, key

    # Alap tisztított név (HD/zárójeles megjegyzés nélkül; a 4K-t a 4K márkanév miatt megtartjuk)
    disp = re.sub(r"\([^)]*\)", "", raw_name)
    disp = re.sub(r"\(.*$", "", disp)
    disp = disp.replace("*", "")
    disp = re.sub(r"\s+\b(HD|UHD|SD)\b\s*$", "", disp, flags=re.I)
    disp = re.sub(r"\s+", " ", disp).strip()
    return disp, is_hd, is_4k, key


def fuzzy_ratio(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b).ratio() * 100.0


# ==============================================================================
# 3. FELDOLGOZÁS, DEDUPLIKÁLÁS, ÖSSZEHASONLÍTÁS
# ==============================================================================

def main() -> None:
    telekom_raw = extract_telekom_raw()
    one_raw = ONE_TV_FAMILY_RAW
    sweet_raw = [
        {
            "raw_name": name,
            "category": cat,
            "is_hd": is_hd,
            "is_4k": is_4k,
            "is_fast": is_fast,
        }
        for name, cat, is_hd, is_4k, is_fast in SWEET_TV_L_RAW_TUPLES
    ]

    # raw_channels.json mentése (auditálhatóság)
    raw_payload = {
        "generated_at": str(date.today()),
        "sources": {
            "telekom": {
                "package": "Telekom TV M / Telekom TV L (Telekom TV_M_202603 / L_202603)",
                "source_file": "lakossagi-aszf-2d-m-fuggelek-csatornakiosztasok-20261101-uj.pdf (1.1.6. szekció, hatályos 2026.11.01. és 2026.11.10.)",
                "url": "https://www.telekom.hu/rolunk/static/sw/file/lakossagi-aszf-2d-m-fuggelek-csatornakiosztasok-20261101-uj.pdf",
                "raw_row_count": len(telekom_raw),
                "channels": telekom_raw,
            },
            "one": {
                "package": "TV Family 2026 (One TV / DVB-C, helyi 501–522 nélkül)",
                "source_file": "DVBC_csatkio_202609-2.pdf (109 digitális csatorna, ebből 65 HD)",
                "url": "https://multimedia.one.hu/pdf/one/applications/csatornakiosztas/DVBC_csatkio_202609-2.pdf",
                "raw_row_count": len(one_raw),
                "channels": one_raw,
            },
            "sweet": {
                "package": "SWEET.TV L (TV-csatornák, VOD nélkül)",
                "source_file": "sweet.tv/hu-hu/tariffs -> Hasonlítsa össze + sweet.tv/hu-hu/tv/hd-csatornak-hu (168 csatorna)",
                "url": "https://sweet.tv/hu-hu/tariffs",
                "raw_row_count": len(sweet_raw),
                "channels": sweet_raw,
            },
        },
    }
    (BASE_DIR / "raw_channels.json").write_text(
        json.dumps(raw_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Normalizált csatornatár: canonical_name -> dict
    channels: Dict[str, Dict] = {}

    def ensure_entry(cname: str, cat: str, is_fast: bool = False) -> Dict:
        if cname not in channels:
            channels[cname] = {
                "name": cname,
                "category": CANONICAL_CATEGORY.get(cname, cat),
                "is_fast": is_fast,
                "telekom": False,
                "telekom_hd": False,
                "telekom_4k": False,
                "telekom_note": "",
                "one": False,
                "one_hd": False,
                "one_4k": False,
                "one_note": "",
                "sweet": False,
                "sweet_hd": False,
                "sweet_4k": False,
                "sweet_note": "",
            }
        return channels[cname]

    # --- Telekom feldolgozás ---
    telekom_excluded = []
    for row in telekom_raw:
        rname = row["raw_name"]
        # Promóciós / bónusz sorok kizárása
        if rname.lower().startswith("filmajánló") or rname.lower().startswith("bónusz"):
            telekom_excluded.append((rname, "promóciós/bónusz"))
            continue
        # Kizárólag IPTV (** jelölt SD sorok) kizárása, ha Telekom TV-t nézünk
        if row["iptv_only"]:
            telekom_excluded.append((rname, "csak IPTV (**), Telekom TV-n a HD verzió érhető el"))
            continue
        cname, is_hd, is_4k, _ = resolve_canonical(rname, "Általános")
        entry = ensure_entry(cname, CANONICAL_CATEGORY.get(cname, "Általános"))
        entry["telekom"] = True
        if is_hd:
            entry["telekom_hd"] = True
        if is_4k:
            entry["telekom_4k"] = True
        if cname == "Telekom Good Game":
            entry["telekom_note"] = "Időszakos e-sport élő közvetítés"
        elif cname == "FEM3 (volt TV2 Klub)":
            entry["telekom_note"] = "ÁSZF-ben még TV2 Klub néven"

    # --- One feldolgozás ---
    for row in one_raw:
        rname = row["raw_name"]
        cname, is_hd, is_4k, _ = resolve_canonical(rname, row["category"])
        entry = ensure_entry(cname, row["category"])
        entry["one"] = True
        if is_hd:
            entry["one_hd"] = True
        if is_4k:
            entry["one_4k"] = True

    # --- SWEET.TV feldolgozás ---
    for row in sweet_raw:
        rname = row["raw_name"]
        cname, _, _, _ = resolve_canonical(rname, row["category"])
        entry = ensure_entry(cname, row["category"], is_fast=row["is_fast"])
        entry["sweet"] = True
        if row["is_fast"]:
            entry["is_fast"] = True
        if row["is_hd"]:
            entry["sweet_hd"] = True
        if row["is_4k"]:
            entry["sweet_4k"] = True
        if cname == "TV Romana":
            entry["sweet_note"] = "HD listában szerepel (hd-csatornak-hu)"

    # --- Fuzzy match ellenőrző log (0.72..0.95) ---
    all_names = sorted(channels.keys())
    fuzzy_lines: List[str] = [
        f"# Bizonytalan csatorna-egyezések ellenőrző naplója ({date.today()})",
        "# Szolgáltatók közti párok 72–99% hasonlósággal (SequenceMatcher), amelyek NEM lettek összevonva.",
        "",
    ]
    fuzzy_hits = 0
    for i in range(len(all_names)):
        for j in range(i + 1, len(all_names)):
            a, b = all_names[i], all_names[j]
            # csak akkor vizsgáljuk, ha legalább részben eltérő szolgáltatókészletük van
            ea, eb = channels[a], channels[b]
            sets_a = (ea["telekom"], ea["one"], ea["sweet"])
            sets_b = (eb["telekom"], eb["one"], eb["sweet"])
            if sets_a == sets_b and sets_a == (True, True, True):
                continue
            ka = clean_name_for_match(a)
            kb = clean_name_for_match(b)
            if not ka or not kb:
                continue
            r = fuzzy_ratio(ka, kb)
            if 72.0 <= r < 100.0:
                fuzzy_hits += 1
                fuzzy_lines.append(
                    f"[{r:5.1f}%] {a!r} (T:{int(ea['telekom'])},O:{int(ea['one'])},S:{int(ea['sweet'])})  <-->  "
                    f"{b!r} (T:{int(eb['telekom'])},O:{int(eb['one'])},S:{int(eb['sweet'])})"
                )
    fuzzy_lines.insert(2, f"# Találatok száma: {fuzzy_hits}")
    (BASE_DIR / "fuzzy_matches.log").write_text(
        "\n".join(fuzzy_lines) + "\n", encoding="utf-8"
    )

    # ==========================================================================
    # 4. STATISZTIKÁK ÉS CSOPORTOK
    # ==========================================================================
    def stats_for(key: str) -> Dict[str, int]:
        items = [c for c in channels.values() if c[key]]
        linear = [c for c in items if not c["is_fast"]]
        fast = [c for c in items if c["is_fast"]]
        hd_or_4k = [c for c in items if c[f"{key}_hd"] or c[f"{key}_4k"]]
        linear_hd = [c for c in linear if c[f"{key}_hd"] or c[f"{key}_4k"]]
        return {
            "total": len(items),
            "linear": len(linear),
            "fast": len(fast),
            "hd": len(hd_or_4k),
            "linear_hd": len(linear_hd),
        }

    st_t = stats_for("telekom")
    st_o = stats_for("one")
    st_s = stats_for("sweet")

    all_linear = [c for c in channels.values() if not c["is_fast"]]
    all_fast = [c for c in channels.values() if c["is_fast"]]

    # Csak 1 szolgáltatónál (lineáris külön + FAST külön)
    excl_t = sorted([c for c in all_linear if c["telekom"] and not c["one"] and not c["sweet"]], key=lambda x: (x["category"], x["name"]))
    excl_o = sorted([c for c in all_linear if c["one"] and not c["telekom"] and not c["sweet"]], key=lambda x: (x["category"], x["name"]))
    excl_s_lin = sorted([c for c in all_linear if c["sweet"] and not c["telekom"] and not c["one"]], key=lambda x: (x["category"], x["name"]))
    excl_s_fast = sorted([c for c in all_fast if c["sweet"]], key=lambda x: (x["category"], x["name"]))

    # Hiányzók (a másik kettőben megvan, ebből az 1-ből hiányzik)
    miss_t = sorted([c for c in all_linear if not c["telekom"] and c["one"] and c["sweet"]], key=lambda x: (x["category"], x["name"]))
    miss_o = sorted([c for c in all_linear if c["telekom"] and not c["one"] and c["sweet"]], key=lambda x: (x["category"], x["name"]))
    miss_s = sorted([c for c in all_linear if c["telekom"] and c["one"] and not c["sweet"]], key=lambda x: (x["category"], x["name"]))

    # Közös mag (mindháromban benne van)
    common = sorted([c for c in all_linear if c["telekom"] and c["one"] and c["sweet"]], key=lambda x: (x["category"], x["name"]))

    # ==========================================================================
    # 5. MARKDOWN ÖSSZEFOGLALÓ (csatorna_diff.md)
    # ==========================================================================
    def hd_tag(c: Dict, key: str) -> str:
        if c[f"{key}_4k"]:
            return "4K"
        if c[f"{key}_hd"]:
            return "HD"
        return "SD"

    md: List[str] = [
        "# Magyar TV-csomag összehasonlítás (2026) — legnagyobb alapcsomagok",
        "",
        f"*Generálva: {date.today()} | Feldolgozó script: `build_comparison.py` | Audit adatok: `raw_channels.json`, `fuzzy_matches.log`*",
        "",
        "## 1. Összehasonlított csomagok és források",
        "",
        "- **Telekom (`Telekom TV M` / `Telekom TV L`):** Kiegészítő csomagok (HBO, Cinemax, 4K, Speak, Night Life, SkyShowtime, DumaTV) és promóciós/bónusz (`Filmajánló`, `Bónusz`) sorok nélkül. Forrás: [Telekom Lakossági ÁSZF 2/d függelék](https://www.telekom.hu/rolunk/static/sw/file/lakossagi-aszf-2d-m-fuggelek-csatornakiosztasok-20261101-uj.pdf) (`1.1.6.` szekció, `Telekom TV_M_202603` / `L_202603`, hatályos: 2026.11.01. és 2026.11.10.). A `**` jelzésű, kizárólag IPTV-n elérhető SD duplikátumok kiszűrve.",
        "- **One (`TV Family 2026`):** Kiegészítők (HBO Pak, Cinemax Pak, SkyShowtime Pak, Active) és helyi településfüggő csatornák (`501–522`) nélkül. Forrás: [One TV Family 2026 csatornakiosztás PDF](https://multimedia.one.hu/pdf/one/applications/csatornakiosztas/DVBC_csatkio_202609-2.pdf) (109 digitális csatorna, ebből 65 HD; egyezik a [one.hu csatornakiosztás](https://www.one.hu/szolgaltatasok/otthoni-szolgaltatasok/csatornakiosztas) élő táblázatával).",
        "- **SWEET.TV (`L` csomag):** Csak a csomagban szereplő TV-csatornák (VOD filmtár nélkül). Forrás: [sweet.tv/hu-hu/tariffs](https://sweet.tv/hu-hu/tariffs) (*Hasonlítsa össze* nézet, L oszlop) és [sweet.tv/hu-hu/tv/hd-csatornak-hu](https://sweet.tv/hu-hu/tv/hd-csatornak-hu).",
        "",
        "## 2. Számvetés táblázat",
        "",
        "| Metrika | Telekom (`TV M/L`) | One (`TV Family`) | SWEET.TV (`L`) | Összes egyedi |",
        "| :--- | :---: | :---: | :---: | :---: |",
        f"| **Összes egyedi csatorna** | {st_t['total']} | {st_o['total']} | {st_s['total']} | {len(channels)} |",
        f"| **Valódi lineáris adó** | {st_t['linear']} | {st_o['linear']} | {st_s['linear']} | {len(all_linear)} |",
        f"| **FAST (ismétlő online) csatorna** | {st_t['fast']} | {st_o['fast']} | {st_s['fast']} | {len(all_fast)} |",
        f"| **HD / 4K csatorna (összes)** | {st_t['hd']} | {st_o['hd']} | {st_s['hd']} | — |",
        f"| **HD lineáris adó** | {st_t['linear_hd']} | {st_o['linear_hd']} | {st_s['linear_hd']} | — |",
        "",
        "> **Megjegyzés a név-normalizáláshoz (2026-os változások):** A **TV2 Klub** 2026. március 8-án visszavette a **FEM3** nevet (`FEM3 == TV2 Klub`), a **VIASAT Film** helyét az **AXN Crime** vette át, a **FilmBox HD** új neve **FilmBox+ One**, az **ATV Spirit** új neve **ATV Extra**, az **Epic Drama** pedig **Viasat Epic Drama**. A cseh/szlovák **Šláger** zenei csatornák (`Šláger Muzika / Originál / Premium`) **nem** azonosak a magyar **Sláger TV**-vel.",
        "",
        "## 3. Kizárólagos csatornák (csak 1 szolgáltatónál érhető el)",
        "",
        f"### Telekom TV M/L exkluzív ({len(excl_t)} lineáris csatorna)",
    ]
    for c in excl_t:
        md.append(f"- **{c['name']}** ({c['category']}, {hd_tag(c, 'telekom')})")

    md += ["", f"### One TV Family exkluzív ({len(excl_o)} lineáris csatorna)"]
    for c in excl_o:
        md.append(f"- **{c['name']}** ({c['category']}, {hd_tag(c, 'one')})")

    md += ["", f"### SWEET.TV L exkluzív — valódi lineáris ({len(excl_s_lin)} csatorna)"]
    for c in excl_s_lin:
        md.append(f"- **{c['name']}** ({c['category']}, {hd_tag(c, 'sweet')})")

    md += [
        "",
        f"### SWEET.TV L — FAST csatornák ({len(excl_s_fast)} online tematikus csatorna)",
        "<details><summary>Kattints a teljes FAST lista megnyitásához</summary>",
        "",
    ]
    for c in excl_s_fast:
        md.append(f"- {c['name']} ({c['category']}, {hd_tag(c, 'sweet')})")
    md += ["", "</details>", ""]

    md += [
        "## 4. Hiányzók listája (a másik kettőben megvan, ebből az 1-ből hiányzik)",
        "",
        f"### Hiányzik a Telekom TV M/L-ből ({len(miss_t)} csatorna)",
    ]
    for c in miss_t:
        md.append(f"- **{c['name']}** ({c['category']} — One: {hd_tag(c, 'one')}, SWEET: {hd_tag(c, 'sweet')})")

    md += ["", f"### Hiányzik a One TV Family-ből ({len(miss_o)} csatorna)"]
    for c in miss_o:
        md.append(f"- **{c['name']}** ({c['category']} — Telekom: {hd_tag(c, 'telekom')}, SWEET: {hd_tag(c, 'sweet')})")

    md += ["", f"### Hiányzik a SWEET.TV L-ből ({len(miss_s)} csatorna)"]
    for c in miss_s:
        md.append(f"- **{c['name']}** ({c['category']} — Telekom: {hd_tag(c, 'telekom')}, One: {hd_tag(c, 'one')})")

    # Közös mag kategóriánként
    md += ["", f"## 5. Közös mag — mindhárom szolgáltatóban benne van ({len(common)} csatorna)", ""]
    by_cat: Dict[str, List[str]] = {}
    for c in common:
        by_cat.setdefault(c["category"], []).append(c["name"])
    for cat in sorted(by_cat.keys()):
        md.append(f"- **{cat} ({len(by_cat[cat])}):** " + ", ".join(by_cat[cat]))

    # Kiszűrt Telekom sorok naplója
    md += ["", "## 6. Adattisztítási jegyzetek", ""]
    md.append(f"- **Telekom kiszűrt sorok (`1.1.6.` táblából):** {len(telekom_excluded)} sor — " + ", ".join(f"`{r}` ({why})" for r, why in telekom_excluded))
    md.append(f"- **Bizonytalan fuzzy egyezések száma (`fuzzy_matches.log`):** {fuzzy_hits}")
    md.append("")

    (BASE_DIR / "csatorna_diff.md").write_text("\n".join(md), encoding="utf-8")

    # ==========================================================================
    # 6. INTERAKTÍV HTML TÁBLÁZAT (csatorna_osszehasonlitas.html)
    # ==========================================================================
    category_order = {
        "Közszolgálati": 0,
        "Általános": 1,
        "Film": 2,
        "Sport": 3,
        "Ismeretterjesztő": 4,
        "Gasztronómia": 5,
        "Életmód": 6,
        "Gyerek": 7,
        "Hírek": 8,
        "Zene": 9,
        "Közösségi/Vallási": 10,
        "Külföldi": 11,
        "Felnőtt": 12,
    }
    sorted_all = sorted(
        channels.values(),
        key=lambda x: (x["is_fast"], category_order.get(x["category"], 99), x["category"], x["name"].lower()),
    )
    js_rows = []
    for c in sorted_all:
        notes = []
        if c["telekom"]:
            notes.append(f"T:{hd_tag(c, 'telekom')}")
        if c["one"]:
            notes.append(f"O:{hd_tag(c, 'one')}")
        if c["sweet"]:
            notes.append(f"S:{hd_tag(c, 'sweet')}")
        for extra in (c["telekom_note"], c["one_note"], c["sweet_note"]):
            if extra:
                notes.append(extra)
        js_rows.append({
            "name": c["name"],
            "cat": c["category"],
            "fast": c["is_fast"],
            "t": c["telekom"],
            "o": c["one"],
            "s": c["sweet"],
            "note": " · ".join(notes),
        })

    html_doc = f"""<!doctype html>
<html lang="hu">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Magyar TV-csatornalista összehasonlítás (2026)</title>
  <style>
    :root {{
      --bg: #f6f7fb;
      --card: #ffffff;
      --text: #1b2230;
      --muted: #606c80;
      --border: #e1e5ef;
      --accent: #2563eb;
      --ok: #15803d;
      --ok-bg: #dcfce7;
      --no: #b91c1c;
      --no-bg: #fee2e2;
      --fast: #92400e;
      --fast-bg: #fef3c7;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 24px 16px 48px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
    }}
    .wrap {{ max-width: 1200px; margin: 0 auto; }}
    header {{ margin-bottom: 16px; }}
    h1 {{ margin: 0 0 6px; font-size: 1.55rem; }}
    .sub {{ color: var(--muted); font-size: 0.9rem; }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 10px;
      margin: 16px 0;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
    }}
    .card .lbl {{ font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: .04em; }}
    .card .val {{ font-size: 1.35rem; font-weight: 700; margin-top: 4px; }}
    .card .det {{ font-size: 0.8rem; color: var(--muted); margin-top: 2px; }}
    .controls {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px;
      margin-bottom: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    #search {{
      width: 100%;
      padding: 9px 12px;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 0.95rem;
    }}
    .btns {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    button.flt {{
      border: 1px solid var(--border);
      background: #fff;
      color: var(--text);
      padding: 6px 11px;
      border-radius: 999px;
      font-size: 0.82rem;
      cursor: pointer;
    }}
    button.flt.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
      font-weight: 600;
    }}
    .table-wrap {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      overflow-x: auto;
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
    th, td {{ padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
    th {{ background: #f0f3f9; font-weight: 600; position: sticky; top: 0; }}
    tr:hover td {{ background: #fafbff; }}
    td.center, th.center {{ text-align: center; }}
    .pill {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.76rem;
      font-weight: 600;
    }}
    .yes {{ color: var(--ok); background: var(--ok-bg); }}
    .no {{ color: var(--no); background: var(--no-bg); }}
    .fast {{ color: var(--fast); background: var(--fast-bg); }}
    .count {{ font-size: 0.82rem; color: var(--muted); }}
    .note {{ color: var(--muted); font-size: 0.8rem; }}

    /* Mobil nézet: kártyás elrendezés, hogy minden szolgáltató egyszerre látszódjon */
    @media (max-width: 680px) {{
      body {{ padding: 14px 10px 36px; }}
      h1 {{ font-size: 1.25rem; }}
      .sub {{ font-size: 0.82rem; }}
      .cards {{ grid-template-columns: repeat(2, 1fr); gap: 8px; }}
      .card {{ padding: 10px 11px; }}
      .card .val {{ font-size: 1.2rem; }}
      .table-wrap {{ background: transparent; border: none; overflow-x: visible; }}
      table, tbody, tr, td {{ display: block; width: 100%; }}
      thead {{ display: none; }}
      tbody tr {{
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: 10px;
        margin-bottom: 8px;
        padding: 10px 12px;
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        grid-template-areas:
          "name name fast"
          "cat cat cat"
          "t o s"
          "note note note";
        gap: 6px 8px;
        align-items: center;
      }}
      tbody tr:hover td {{ background: transparent; }}
      td {{
        padding: 0;
        border: none;
        text-align: left !important;
      }}
      td.col-name {{ grid-area: name; font-size: 0.96rem; }}
      td.col-fast {{ grid-area: fast; text-align: right !important; }}
      td.col-cat {{ grid-area: cat; font-size: 0.78rem; color: var(--muted); }}
      td.col-t {{ grid-area: t; }}
      td.col-o {{ grid-area: o; }}
      td.col-s {{ grid-area: s; }}
      td.col-note {{ grid-area: note; font-size: 0.76rem; color: var(--muted); padding-top: 2px; border-top: 1px solid var(--border); }}
      td.col-note:empty {{ display: none; }}
      td.col-t::before, td.col-o::before, td.col-s::before {{
        display: block;
        font-size: 0.68rem;
        color: var(--muted);
        text-transform: uppercase;
        letter-spacing: 0.03em;
        margin-bottom: 2px;
      }}
      td.col-t::before {{ content: "Telekom"; }}
      td.col-o::before {{ content: "One"; }}
      td.col-s::before {{ content: "SWEET.TV"; }}
      td.col-t, td.col-o, td.col-s {{
        background: #f8f9fc;
        border-radius: 6px;
        padding: 5px 6px;
        text-align: center !important;
      }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>Magyar TV-csatornalista összehasonlítás (2026)</h1>
      <div class="sub">
        Legnagyobb alapcsomagok kiegészítők nélkül: <strong>Telekom TV M/L</strong> (2026.11 ÁSZF) ·
        <strong>One TV Family 2026</strong> (helyi 501–522 nélkül) ·
        <strong>SWEET.TV L</strong> (VOD nélkül) · Generálva: {date.today()}
      </div>
    </header>

    <section class="cards">
      <div class="card">
        <div class="lbl">Telekom TV M/L</div>
        <div class="val">{st_t['total']}</div>
        <div class="det">{st_t['linear']} lineáris · {st_t['hd']} HD</div>
      </div>
      <div class="card">
        <div class="lbl">One TV Family 2026</div>
        <div class="val">{st_o['total']}</div>
        <div class="det">{st_o['linear']} lineáris · {st_o['hd']} HD</div>
      </div>
      <div class="card">
        <div class="lbl">SWEET.TV L</div>
        <div class="val">{st_s['total']}</div>
        <div class="det">{st_s['linear']} lineáris · {st_s['fast']} FAST · {st_s['hd']} HD/4K</div>
      </div>
      <div class="card">
        <div class="lbl">Közös mag (mind 3)</div>
        <div class="val">{len(common)}</div>
        <div class="det">Összes egyedi: {len(channels)} ({len(all_linear)} lineáris)</div>
      </div>
    </section>

    <section class="controls">
      <input id="search" type="search" placeholder="Keresés csatornanévre, kategóriára vagy megjegyzésre...">
      <div class="btns" id="filters">
        <button class="flt active" data-f="all">Mind</button>
        <button class="flt" data-f="diff">Csak eltérések</button>
        <button class="flt" data-f="nofast">FAST elrejtése</button>
        <button class="flt" data-f="cat:Sport">Sport</button>
        <button class="flt" data-f="cat:Film">Film</button>
        <button class="flt" data-f="cat:Ismeretterjesztő">Ismeretterjesztő</button>
        <button class="flt" data-f="cat:Gyerek">Gyerek</button>
        <button class="flt" data-f="cat:Zene">Zene</button>
        <button class="flt" data-f="cat:Külföldi">Külföldi</button>
      </div>
      <div class="count" id="count"></div>
    </section>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Csatornanév</th>
            <th>Kategória</th>
            <th class="center">FAST?</th>
            <th class="center">Telekom</th>
            <th class="center">One</th>
            <th class="center">SWEET.TV</th>
            <th>Megjegyzés/HD</th>
          </tr>
        </thead>
        <tbody id="tbody"></tbody>
      </table>
    </div>
  </div>

  <script>
    const DATA = {json.dumps(js_rows, ensure_ascii=False)};
    let activeFilter = "all";
    const tbody = document.getElementById("tbody");
    const countEl = document.getElementById("count");
    const searchEl = document.getElementById("search");

    function badge(val) {{
      return val ? '<span class="pill yes">✓</span>' : '<span class="pill no">—</span>';
    }}
    function esc(s) {{
      return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    }}

    function render() {{
      const q = searchEl.value.trim().toLowerCase();
      const filtered = DATA.filter(r => {{
        if (activeFilter === "diff" && (r.t && r.o && r.s)) return false;
        if (activeFilter === "nofast" && r.fast) return false;
        if (activeFilter.startsWith("cat:") && r.cat !== activeFilter.slice(4)) return false;
        if (q) {{
          const hay = (r.name + " " + r.cat + " " + r.note).toLowerCase();
          if (!hay.includes(q)) return false;
        }}
        return true;
      }});
      countEl.textContent = `Megjelenítve: ${{filtered.length}} / ${{DATA.length}} csatorna`;
      tbody.innerHTML = filtered.map(r => `
        <tr>
          <td class="col-name"><strong>${{esc(r.name)}}</strong></td>
          <td class="col-cat">${{esc(r.cat)}}</td>
          <td class="col-fast center">${{r.fast ? '<span class="pill fast">FAST</span>' : ''}}</td>
          <td class="col-t center">${{badge(r.t)}}</td>
          <td class="col-o center">${{badge(r.o)}}</td>
          <td class="col-s center">${{badge(r.s)}}</td>
          <td class="col-note note">${{esc(r.note)}}</td>
        </tr>
      `).join("");
    }}

    document.getElementById("filters").addEventListener("click", e => {{
      const btn = e.target.closest("button.flt");
      if (!btn) return;
      document.querySelectorAll("button.flt").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      activeFilter = btn.dataset.f;
      render();
    }});
    searchEl.addEventListener("input", render);
    render();
  </script>
</body>
</html>
"""
    (BASE_DIR / "csatorna_osszehasonlitas.html").write_text(html_doc, encoding="utf-8")

    # Konzolos összegzés
    print(f"Telekom TV M/L:  total={st_t['total']}, linear={st_t['linear']}, hd={st_t['hd']}")
    print(f"One TV Family:   total={st_o['total']}, linear={st_o['linear']}, hd={st_o['hd']}")
    print(f"SWEET.TV L:      total={st_s['total']}, linear={st_s['linear']}, fast={st_s['fast']}, hd/4k={st_s['hd']}")
    print(f"Total unique:    {len(channels)} (linear={len(all_linear)}, fast={len(all_fast)})")
    print(f"Common (all 3):  {len(common)}")
    print(f"Exclusive T/O/S(lin)/S(fast): {len(excl_t)} / {len(excl_o)} / {len(excl_s_lin)} / {len(excl_s_fast)}")
    print(f"Missing T/O/S:   {len(miss_t)} / {len(miss_o)} / {len(miss_s)}")
    print(f"Fuzzy hits logged: {fuzzy_hits}")
    print(f"Telekom excluded rows: {len(telekom_excluded)}")


if __name__ == "__main__":
    main()

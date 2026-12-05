import pandas as pd, numpy as np, json, re, collections
from helpers import *

from pathlib import Path
D = str(Path(__file__).resolve().parent.parent / "data") + "/"

# ---------------------------------------------------------------- Netflix
def netflix():
    x = pd.read_excel(D + "netflix_titles.xlsx", sheet_name=None)
    t = x["netflix_titles"]
    raw = len(t)
    t = t[t.type.isin(["Movie", "TV Show"]) & t.show_id.notna()].copy()
    dropped = raw - len(t)
    t["show_id"] = t.show_id.astype("int64")
    t["added"] = pd.to_datetime(t.date_added, errors="coerce")
    t["mins"] = pd.to_numeric(t.duration_minutes, errors="coerce")
    t["seasons"] = pd.to_numeric(t.duration_seasons, errors="coerce")
    t["release_year"] = pd.to_numeric(t.release_year, errors="coerce")
    ctry = x["netflix_titles_countries"]; cat = x["netflix_titles_category"]; cast = x["netflix_titles_cast"]; dirs = x["netflix_titles_directors"]
    views = {}
    years = list(range(2014, 2021))
    for key in ["All titles", "Movie", "TV Show"]:
        d = t if key == "All titles" else t[t.type == key]
        ids = set(d.show_id)
        add = d[d.added.dt.year >= 2014].pivot_table(index=d.added.dt.year, columns="type", values="show_id", aggfunc="count").reindex(years).fillna(0)
        cc = ctry[ctry.show_id.isin(ids)].country.value_counts().head(10)
        gg = cat[cat.show_id.isin(ids)].listed_in.value_counts().head(10)
        rr = d.rating.value_counts().head(10)
        dec = (d.release_year // 10 * 10).value_counts().sort_index()
        dec = dec[dec.index >= 1950]
        charts = [
            ch("bar", "Titles added to Netflix by year", "2020 covers January only, so it is partial", years, [S(k, add[k].values if k in add else [0]*len(years), slot=i) for i, k in enumerate(["Movie", "TV Show"]) if (key == "All titles" or k == key)], fmt="int", stacked=True, span=2),
            ch("hbar", "Top 10 production countries", "Titles can list several countries", list(cc.index), [S("Titles", cc.values)], fmt="int"),
            ch("hbar", "Top 10 genres / categories", "Netflix 'listed_in' tags", list(gg.index), [S("Titles", gg.values)], fmt="int"),
        ]
        if key != "TV Show":
            m = d.mins.dropna()
            bins = [0, 60, 80, 90, 100, 110, 120, 150, 400]
            lab = ["<60", "60–79", "80–89", "90–99", "100–109", "110–119", "120–149", "150+"]
            h = pd.cut(m, bins, labels=lab, right=False).value_counts().reindex(lab)
            charts.append(ch("bar", "Movie running time", f"Median {m.median():.0f} minutes", lab, [S("Movies", h.values)], fmt="int", xTitle="Minutes"))
        if key != "Movie":
            sz = d.seasons.dropna(); sz = sz[sz < 100]
            sb = sz.clip(upper=6).astype(int).value_counts().sort_index()
            charts.append(ch("bar", "TV show length", f"{(sz==1).mean()*100:.0f}% of shows have a single season", [("6+" if i == 6 else str(i)) for i in sb.index], [S("Shows", sb.values)], fmt="int", xTitle="Seasons"))
        if key == "All titles":
            topcast = cast.cast.value_counts().head(10)
            charts.append(ch("hbar", "Most frequent cast members", "Number of titles", list(topcast.index), [S("Titles", topcast.values)], fmt="int"))
        charts += [
            ch("hbar", "Content ratings", "Mature audiences dominate", list(rr.index), [S("Titles", rr.values)], fmt="int"),
            ch("bar", "Release decade", "When the catalogue was originally released", [f"{int(v)}s" for v in dec.index], [S("Titles", dec.values)], fmt="int", span=2),
        ]
        views[key] = {
            "kpis": [
                ["Titles", n(len(d)), f"{(d.type=='Movie').mean()*100:.0f}% movies"],
                ["Countries", n(ctry[ctry.show_id.isin(ids)].country.nunique()), f"US share {ctry[ctry.show_id.isin(ids)].country.eq('United States').sum()/len(ids)*100:.0f}% of titles"],
                ["Added 2019", n((d.added.dt.year == 2019).sum()), f"vs {n((d.added.dt.year == 2016).sum())} in 2016"],
                ["Median release year", f"{d.release_year.median():.0f}", f"Oldest {d.release_year.min():.0f}"],
            ],
            "charts": charts,
        }
    a19, a16 = (t.added.dt.year == 2019).sum(), (t.added.dt.year == 2016).sum()
    us = ctry.country.eq("United States").sum() / len(t) * 100
    india = ctry.country.eq("India").sum()
    tvma = (t.rating.isin(["TV-MA", "R", "NC-17"])).mean() * 100
    one = (t.seasons == 1).sum() / t.seasons.notna().sum() * 100
    return {
        "slug": "netflix-content-analysis", "title": "Netflix Catalogue Analysis", "eyebrow": "Entertainment analytics · Streaming",
        "lede": "6,232 Netflix titles across five linked tables (titles, countries, categories, cast, directors): catalogue growth, where content comes from, and what it looks like.",
        "source": "netflix_titles.xlsx (5 sheets)", "filterLabel": "Type", "views": views,
        "insights": [
            f"The catalogue grew fast: {n(a19)} titles were added in 2019, {a19/a16:.1f}× the {n(a16)} added in 2016.",
            f"Movies are {(t.type=='Movie').mean()*100:.0f}% of titles; TV shows were about a third of 2019 additions, up from roughly a quarter in 2014.",
            f"The US is linked to {us:.0f}% of titles; India is a clear second ({n(india)} titles).",
            f"{tvma:.0f}% of titles carry adult ratings (TV-MA, R or NC-17), so the catalogue skews to mature audiences.",
            f"{one:.0f}% of TV shows have only one season, which fits Netflix commissioning many new series and renewing few.",
        ],
        "method": [
            f"Joined the titles table to its country, category and cast bridge tables on show_id (one-to-many).",
            f"Dropped {dropped} malformed row(s) whose columns had shifted (type and duration fields held IDs).",
            "Coerced duration_minutes, duration_seasons and release_year to numeric; parsed date_added.",
            "Type filter recomputes every chart; running-time and season charts appear only for the relevant type.",
        ],
        "deck": {"headline": f"Netflix added {a19/a16:.1f}× more titles in 2019 than in 2016"},
    }


# ---------------------------------------------------------------- Hollywood
def hollywood():
    h = pd.read_csv(D + "HollywoodsMostProfitableStories.csv")
    h.columns = [c.replace("  ", " ").strip() for c in h.columns]
    h["Lead Studio"] = h["Lead Studio"].fillna("Unknown")
    raw = len(h)
    h = h.drop_duplicates("Film")
    dup = raw - len(h)
    views = {}
    for key in ["All genres", "Comedy", "Romance", "Drama"]:
        d = h if key == "All genres" else h[h.Genre == key]
        pts = [{"x": r["Rotten Tomatoes %"], "y": r["Audience score %"], "label": r.Film} for _, r in d.dropna(subset=["Rotten Tomatoes %", "Audience score %"]).iterrows()]
        st = d.groupby("Lead Studio")["Worldwide Gross"].sum().sort_values(ascending=False).head(8)
        top = d.dropna(subset=["Profitability"]).sort_values("Profitability", ascending=False).head(10)
        yr = d.groupby("Year")["Worldwide Gross"].agg(["sum", "count"])
        charts = [
            ch("scatter", "Critics vs audiences", "Each dot is a film; hover for the title", series=[{"name": "Films", "points": pts}], xTitle="Rotten Tomatoes %", yTitle="Audience score %", fmt="int", xfmt="int", pointLabel="Film", xMin=0, xMaxV=100, yMin=0, yMax=100, tall=True, span=2),
            ch("hbar", "Worldwide gross by lead studio", "Top 8 studios, $m", list(st.index), [S("Gross", st.values)], fmt="usdm"),
            ch("hbar", "Most profitable films", "Profitability = gross ÷ budget (×)", list(top.Film), [S("Profitability", top.Profitability.values)], fmt="dec1", suffix="×"),
            ch("bar", "Worldwide gross by release year", "$m", list(yr.index), [S("Gross", yr["sum"].values)], fmt="usdm"),
        ]
        if key == "All genres":
            g = h.groupby("Genre").agg(films=("Film", "count"), prof=("Profitability", "median"), gross=("Worldwide Gross", "median")).sort_values("films", ascending=False)
            charts.append(ch("bar", "Median profitability by genre", "Romance and drama return the most per dollar", list(g.index), [S("Median profitability", g.prof.values)], fmt="dec1", suffix="×"))
        else:
            g = d.groupby("Lead Studio").Film.count().sort_values(ascending=False).head(8)
            charts.append(ch("bar", "Films by lead studio", f"{key} titles", list(g.index), [S("Films", g.values)], fmt="int"))
        r = d[["Rotten Tomatoes %", "Audience score %"]].corr().iloc[0, 1]
        views[key] = {
            "kpis": [
                ["Films", n(len(d)), f"{d.Year.min()}–{d.Year.max()}"],
                ["Worldwide gross", f"${d['Worldwide Gross'].sum():,.0f}m", f"Median ${d['Worldwide Gross'].median():.0f}m per film"],
                ["Median profitability", f"{d.Profitability.median():.1f}×", "Gross ÷ budget"],
                ["Critic–audience correlation", f"r = {r:.2f}", f"Avg RT {d['Rotten Tomatoes %'].mean():.0f}% · audience {d['Audience score %'].mean():.0f}%"],
            ],
            "charts": charts,
        }
    r = h[["Rotten Tomatoes %", "Audience score %"]].corr().iloc[0, 1]
    rp = h[["Rotten Tomatoes %", "Profitability"]].corr().iloc[0, 1]
    st = h.groupby("Lead Studio")["Worldwide Gross"].sum().sort_values()
    top = h.sort_values("Profitability").dropna(subset=["Profitability"]).iloc[-1]
    gm = h.groupby("Genre").Profitability.median()
    return {
        "slug": "hollywood-profitability-analysis", "title": "Hollywood's Most Profitable Stories", "eyebrow": "Entertainment analytics · Film",
        "lede": "74 films released 2007–2011: do critics and audiences agree, which studios earn the most, and which stories return the most per dollar?",
        "source": "HollywoodsMostProfitableStories.csv (Information is Beautiful)", "filterLabel": "Genre", "views": views,
        "insights": [
            f"Critics and audiences broadly agree (r = {r:.2f}), but critic scores barely relate to profitability (r = {rp:.2f}).",
            f"{st.index[-1]} leads worldwide gross ({'$'}{st.iloc[-1]:,.0f}m), led by Sex and the City and its sequel.",
            f"{top.Film} is the stand-out at {top.Profitability:.0f}× its budget, a very low-budget film.",
            f"Comedy makes up {(h.Genre=='Comedy').mean()*100:.0f}% of the list; median profitability is {gm.get('Comedy', np.nan):.1f}× for comedy vs {gm.get('Romance', np.nan):.1f}× for romance.",
            "Animation and action have very few films here, so treat their genre medians as indicative only.",
        ],
        "method": [
            "Cleaned the double space in 'Audience  score %'; filled 1 missing studio as 'Unknown'.",
            f"Checked for duplicate film titles ({dup} removed); 3 films lack a profitability figure and are left out of profit charts.",
            "Correlations are Pearson r on films with both scores present.",
            "Genre filter applies to every chart; the scatter supports hover to identify titles.",
        ],
        "deck": {"headline": f"Critics and audiences agree (r = {r:.2f}), but neither predicts profit"},
    }


# ---------------------------------------------------------------- Anime characters
def _height_cm(v):
    m = re.search(r"(\d{2,3}(?:\.\d)?)\s*cm", str(v))
    if m:
        x = float(m.group(1))
        return x if 50 <= x <= 250 else None
    return None

def _gender(v):
    s = str(v).lower().strip()
    if s.startswith("female") or s in ("f", "woman", "girl"): return "Female"
    if s.startswith("male") or s in ("m", "man", "boy"): return "Male"
    return None

MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"]

def anime():
    a = pd.read_csv(D + "mal_characters_detailed.csv", usecols=["character_id", "full_name", "attributes", "description"])
    total = len(a)
    a["description"] = a.description.where(~a.description.fillna("").str.strip().isin(["No biography written."]))
    a["desc_words"] = a.description.fillna("").str.split().str.len()
    placeholder = int(total - (a.desc_words > 0).sum())
    rows = []
    fieldcount = collections.Counter()
    for cid, s in zip(a.character_id, a.attributes):
        if not isinstance(s, str):
            continue
        try:
            items = json.loads(s)
        except Exception:
            continue
        rec = {"character_id": cid}
        for it in items:
            k = str(it.get("name", "")).strip().lower(); v = str(it.get("value", "")).strip()
            fieldcount[k.title()] += 1
            if k in ("blood type", "bloodtype"):
                m = re.match(r"^(AB|A|B|O)\b", v.upper().replace(" TYPE", "").strip())
                if m: rec["blood"] = m.group(1)
            elif k == "height":
                rec["height"] = _height_cm(v)
            elif k in ("gender", "sex"):
                rec["gender"] = _gender(v)
            elif k in ("birthday", "birthdate", "date of birth", "birth date"):
                for i, mn in enumerate(MONTHS):
                    if mn.lower() in v.lower() or mn[:3].lower() + " " in v.lower():
                        rec["bmonth"] = i + 1; break
            elif k == "age":
                m = re.match(r"^(\d{1,3})\b", v)
                if m and 1 <= int(m.group(1)) <= 120: rec["age"] = int(m.group(1))
        rows.append(rec)
    at = pd.DataFrame(rows)
    with_attr = len(at)
    with_desc = int((a.desc_words >= 10).sum())
    first = a.full_name.dropna().str.split().str[0]
    views = {}
    jp = {"A": 40, "O": 30, "B": 20, "AB": 10}
    for key in ["All characters", "Female", "Male"]:
        d = at if key == "All characters" else at[at.gender == key]
        bt = d.blood.value_counts(normalize=True).reindex(["A", "O", "B", "AB"]).fillna(0) * 100
        bm = d.bmonth.dropna().astype(int).value_counts().reindex(range(1, 13), fill_value=0)
        hb = [130, 140, 150, 160, 170, 180, 190, 200, 260]
        hl = ["<140", "140–149", "150–159", "160–169", "170–179", "180–189", "190–199", "200+"]
        def hist(x):
            return pd.cut(x.dropna(), [0] + hb[1:], labels=hl, right=False).value_counts().reindex(hl).fillna(0).values
        if key == "All characters":
            hs = [S("Female", hist(at[at.gender == "Female"].height), slot=0), S("Male", hist(at[at.gender == "Male"].height), slot=1)]
            hsub = f"Median female {at[at.gender=='Female'].height.median():.0f} cm · male {at[at.gender=='Male'].height.median():.0f} cm (where gender is listed)"
        else:
            hs = [S(key, hist(d.height), slot=0 if key == "Female" else 1)]
            hsub = f"Median {d.height.median():.0f} cm"
        ages = d.age.dropna()
        ab = pd.cut(ages, [0, 13, 18, 25, 35, 50, 1000], labels=["Under 13", "13–17", "18–24", "25–34", "35–49", "50+"], right=False).value_counts().reindex(["Under 13", "13–17", "18–24", "25–34", "35–49", "50+"]).fillna(0)
        charts = [
            ch("bar", "Blood type: characters vs Japan's population", "Share of characters with a listed blood type", ["A", "O", "B", "AB"], [S("Characters", bt.values, slot=0), S("Japan population (approx.)", [jp[k] for k in ["A", "O", "B", "AB"]], color="muted")], fmt="pct"),
            ch("bar", "Height distribution", hsub, hl, hs, fmt="int", xTitle="cm"),
            ch("bar", "Stated age", f"Median {ages.median():.0f} · {(ages.between(13,17)).mean()*100:.0f}% are teenagers", list(ab.index), [S("Characters", ab.values)], fmt="int"),
            ch("bar", "Birthday month", "Where a birthday is listed", [m[:3] for m in MONTHS], [S("Characters", bm.values)], fmt="int"),
        ]
        if key == "All characters":
            ff = pd.Series(fieldcount).sort_values(ascending=False).head(12)
            charts.insert(0, ch("hbar", "Most common profile fields", f"Across {n(with_attr)} characters with structured attributes", list(ff.index), [S("Characters", ff.values)], fmt="int"))
            dw = pd.cut(a.desc_words[a.desc_words > 0], [0, 25, 50, 100, 200, 400, 100000], labels=["1–24", "25–49", "50–99", "100–199", "200–399", "400+"], right=False).value_counts().reindex(["1–24", "25–49", "50–99", "100–199", "200–399", "400+"])
            charts.append(ch("bar", "Description length", f"Words per biography; median {a.desc_words[a.desc_words>0].median():.0f}", list(dw.index), [S("Characters", dw.values)], fmt="int", xTitle="Words"))
        views[key] = {
            "kpis": [
                ["Characters", n(total if key == "All characters" else len(d)), "MyAnimeList database" if key == "All characters" else "With gender listed"],
                ["With a real biography (10+ words)", pct(with_desc / total * 100, 0) if key == "All characters" else "–", f"{n(with_desc)} characters" if key == "All characters" else ""],
                ["With structured attributes", pct(with_attr / total * 100, 1) if key == "All characters" else n(len(d)), f"{n(with_attr)} characters" if key == "All characters" else "Profiles parsed"],
                ["Median height", f"{d.height.median():.0f} cm", f"{n(d.height.notna().sum())} with height"],
            ],
            "charts": charts,
        }
    bt = at.blood.value_counts(normalize=True) * 100
    fh, mh = at[at.gender == "Female"].height.median(), at[at.gender == "Male"].height.median()
    teen = at.age.dropna().between(13, 17).mean() * 100
    return {
        "slug": "anime-character-analysis", "title": "Anime Character Profiles", "eyebrow": "Entertainment analytics · Text & semi-structured data",
        "lede": "139,497 MyAnimeList characters. Their free-text 'attributes' JSON was parsed into structured fields (blood type, height, age, birthday) to see what typical character profiles look like.",
        "source": "mal_characters_detailed.csv (MyAnimeList)", "filterLabel": "Gender", "views": views,
        "insights": [
            f"Only {with_attr/total*100:.1f}% of characters have structured attributes, and only {with_desc/total*100:.0f}% have a biography of 10+ words; {placeholder/total*100:.0f}% just say 'No biography written.'",
            f"Type A is the most common character blood type ({bt.get('A',0):.0f}%), though below its ~40% share of Japan's population. Type AB is the most over-represented ({bt.get('AB',0):.0f}% vs ~10%).",
            f"Listed male characters are taller (median {mh:.0f} cm) than female characters ({fh:.0f} cm), each a few cm above real Japanese adult averages.",
            f"{teen:.0f}% of characters with a stated age are 13–17, reflecting the medium's focus on school-age protagonists.",
            f"'Age', 'Height' and 'Birthday' are the most commonly filled fields; labels are inconsistent (e.g. 'Blood type' vs 'Blood Type') and needed normalising.",
        ],
        "method": [
            "Treated the placeholder 'No biography written.' as missing; a real biography needs 10+ words (excludes stubs like 'Appears in episode 1.').",
            "Parsed the 'attributes' JSON string per character with json.loads; malformed entries skipped.",
            "Normalised field names (case, synonyms such as Birthday/Birthdate); extracted cm heights by regex, keeping 50–250 cm.",
            "Gender comes from the attribute where stated; blood types matched to A/B/O/AB only.",
            "Japan blood-type shares are widely cited approximations (A 40%, O 30%, B 20%, AB 10%) for comparison only.",
        ],
        "deck": {"headline": f"Only {with_attr/total*100:.1f}% of 139k characters have structured profiles"},
    }

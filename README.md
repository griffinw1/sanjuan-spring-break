# San Juan Spring Break 2027

Planning hub for our group trip to **San Juan, Puerto Rico**: 12 people (Emma counted out for now), **Mar 6–12, 2027**
(backup **Mar 5–11**).

The site ranks rental options from Airbnb and VRBO (single houses that fit everyone, ranked first when it's our own house with its own pool, plus pairs of
nearby listings that fit 12 together). It also shows everyone's profile and has voting built in: pick your name, tap Vote on up to 3 options, save. Everyone sees who picked what.
**Price per person = total ÷ 12.**

## View the site

**https://griffinw1.github.io/sanjuan-spring-break/** (places within 5 km of downtown, plus the 3 group favorites pinned on top)

Beachfront houses and anything farther out: **https://griffinw1.github.io/sanjuan-spring-break/beach.html**

It's a plain static site: `index.html`, `assets/style.css` and `assets/app.js`. There's no build step.
The page reads `data/listings.json` and `data/people.json` when it loads.

To run it locally:

```sh
python3 -m http.server 8000
# open http://localhost:8000
```

(Opening `index.html` directly from disk won't load the data, because browsers block `fetch` on `file://`.)

## Add a rental option

- **Easiest:** [open an issue](https://github.com/griffinw1/sanjuan-spring-break/issues/new?template=new-option.md)
  with the "New option" template and paste the link.
- **Directly:** edit `data/listings.json` on GitHub (pencil icon → commit). Each entry looks like this:

```json
{
  "rank": 1, "kind": "single", "source": "airbnb",
  "name": "…", "url": "https://…", "area": "Condado", "dates": "Mar 6-12",
  "total": 7820, "per_person": 601.54,
  "bedrooms": 7, "beds": 10, "baths": 5, "sleeps": 14,
  "pool": "private", "beach": "walk to beach",
  "rating": 4.9, "reviews": 120, "km": 1.2,
  "why": "…", "photo": "https://…", "shared_in_chat": false
}
```

  - `kind`: `"single"` or `"pair"`. A pair also has a `units` array (one object per listing, same fields)
    and an optional `apart_m` (meters between the two).
  - `pool`: `"private"`, `"shared"`, `"yes"` or `"none"`.
  - `dates`: `"Mar 6-12"` or `"Mar 5-11"`. The optional `alt: {"dates", "total"}` holds the same place's price for the other window.
  - `km`: distance to the nightlife area.
  - `per_person` is shown as `total ÷ 12`. The site recomputes it from `total`.

## Edit your profile

See [`people/README.md`](people/README.md). In short: open `people/<your-first-name>.md` on GitHub,
click the pencil icon, edit, and commit. To start a new profile, copy `people/_template.md`.

## Settings

The top of `assets/app.js` has two settings:

- `REPO_URL`: the GitHub repo used for profile and issue links.
- `KV_BASE` / `KV_APP`: where votes are saved (keyvalue.immanuel.co, a free no-login store; one key per person slug). Anyone with the site can change votes, so every vote shows a name.

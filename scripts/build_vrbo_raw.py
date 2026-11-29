"""Build data/vrbo_raw.json from VRBO data scraped 2026-11-28 via Chrome (search cards + listing-page meta).

Rows: id|suffix|dates|total|alt_total(other window)|name|bedrooms|beds|baths|sleeps|pool|beach|rating|reviews|area|lat|lng|img|kind|note
- total = VRBO search-card "$X for 6 nights · All fees included" (fees included, taxes excluded per VRBO wording).
- sleeps/lat/lng from the listing page (itemProp meta / "Sleeps N"); suffix 'ha' = legacy listing URL form.
"""
import json, os
IMG = "https://media.vrbo.com/lodging/"
ROWS = r"""
4391724||Mar 6-12|14557|14477|Pool Mansion walk to Beach, sleeps 30+guests|11|22||30|private|7 min walk|10|2|Ocean Park|18.44967|-66.047699|113000000/112360000/112356200/112356154/493e5b1a.jpg|single|
4704172|ha|Mar 6-12|6421|6626|Walk to Isla Verde Beach! Home w/ Heated Pool|7|12||22|private|walk to beach (Isla Verde)|8.8|56|Isla Verde|18.44167|-66.02615|22000000/21670000/21661100/21661088/73f5d928.jpg|single|
9915818|ha|Mar 6-12|14753|14465|Santorini Villa 9BDR+9BA Ocean Park Pool Beach House|9|12|9|23|private|13 min walk|9.4|10|Ocean Park|18.452097|-66.050423|102000000/101460000/101451200/101451144/8f1b8cb7.jpg|single|
130301938||Mar 6-12|13591|13591|Villa Paradiso|9|11|||private|beachfront|10|1|San Juan (unverified)|||131000000/130310000/130302000/130301938/c74711f4.jpg|single|listing page would not load for sleeps/coords
4290193|ha|Mar 6-12|8603|8529|8 Bedroom House just 20 steps to the Beach|8|13||18|unknown|1 min walk|9.0|34|Ocean Park|18.454067|-66.057899|24000000/23690000/23688600/23688561/92365efc.jpg|single|
5390901||Mar 6-12|8600|8421|Casa Costa Brava - 8 Room - 16 Guest @ San Juan|8|8||16|unknown|13 min walk|||Santurce (Calle Loiza)|18.449133|-66.053476|134000000/133830000/133820100/133820058/2f00e5e9.jpg|single|new listing
5152013||Mar 6-12|14191|14043|Oceanfront Villa 9 Bedrooms/9 EnSuite Baths & Pool|9|11|9|18|private|beachfront|10|3|Ocean Park|18.451149|-66.041465|128000000/127330000/127327400/127327313/d745c88f.jpg|single|
2726121||Mar 6-12|4583|4583|Luxury house with a pool with + no chores!|5|10||16|private|drive|9.4|23|Guaynabo|18.393373|-66.117372|77000000/76640000/76633000/76632976/8d61a023.jpg|single|
5552768||Mar 6-12|8390|8353|Calle Loiza Getaway - 11 Bedrooms|11|16||32|private|9 min walk|||Santurce (Calle Loiza)|18.448552|-66.058075|139000000/138410000/138406300/138406254/w500h348x0y0-79453f31.jpg|single|new listing; same property as 5552769 (7BR subset)
9729768|ha|Mar 6-12|11514|11337|The Penthouse SJU 8BDR+7BA - Sleep 24 - Million$View|8|12|7|24|unknown|walk to beach (Isla Verde)|10|14|Isla Verde|18.444399|-66.017266|86000000/85540000/85531400/85531369/4024c659.jpg|single|
3464562||Mar 6-12|6966|6966|Large San Juan Home/ Rooftop Pool / Close to SJU/ Gated Driveway|7|11||14|private|drive (11 min)|10|5|Hato Rey area|18.418696|-66.050794|96000000/95380000/95376500/95376423/4844e98e.jpg|single|
4796528||Mar 6-12|7769|7605|Isla Verde Ocean View - Entire 1st Floor Suite|6|7||14|shared|walk to beach|10|2|Isla Verde|18.446793|-66.034634|121000000/120180000/120179400/120179395/w1440h647x0y0-37bca3f7.jpg|single|
4705150||Mar 6-12|12897|12633|This listing is for two (2) spacious homes, next to each other|9|12||23|private|6 min walk|9.6|34|Ocean Park|18.449595|-66.04744|119000000/118930000/118926200/118926102/6c8128e9.jpg|single|two adjacent homes
4816860||Mar 6-12|8570|8268|Groups of 16: Condado 8BR, Generator + Cistern|8|8||16|none|9 min walk|||Condado|18.4516|-66.0674|121000000/120390000/120381600/120381522/718d6f9c.jpg|single|same building as 4816857/62/63 (4BR units)
4816864||Mar 6-12|8570|8288|Art Gallery 8BR for 16, Condado, Generator+Cistern|8|8||16|none|9 min walk|8.8|13|Condado|18.4516|-66.0674|121000000/120390000/120381600/120381531/827eb535.jpg|single|same building as 4816860
2504039||Mar 6-12|11316|10934|WE HAVE WATER Stunning Pool House-Private-Sleeps 26-5min walk to IslaVerdeBeach!|7|12||24|private|5 min walk|10|1|Isla Verde|18.440968|-66.029398|72000000/71810000/71806200/71806112/9a30920f.jpg|single|
4384171||Mar 6-12|6009||Five-Minute Elegance: Spacious Side-by-Side Homes|9|||16|unknown|drive|9.2|7|Carolina|18.423192|-65.985958|113000000/112220000/112215000/112214981/0b2e7e6c.jpg|single|
2386040||Mar 6-12|2688|2785|PrivatePool/ 5 Min Airport & Isla Verde Beach/ 5 Bed /3 Bath|5|11|3|14|private|drive (5 min)|9.4|25|Carolina|18.429276|-66.003033|70000000/69670000/69666000/69665924/51f32b2f.jpg|single|
20150476|ha|Mar 6-12|12346|12106|Riviera Villa 8BDR+5BA Pool Hot Tub @Ocean Park|8|8|5|16|private|9 min walk|10|8|Ocean Park|18.451311|-66.054045|117000000/116480000/116477100/116477011/8398b3c4.jpg|single|whole building = 20150475 + 20150473 units
4072692||Mar 6-12|3982|3965|Large Group Getaway for 15 Near Beaches & Airport|8|11||14|unknown|drive|10|1|Carolina|18.429192|-65.979459|107000000/106450000/106441100/106441043/483ceb7d.jpg|single|
20177739|ha|Mar 6-12|20433|19625|Portofino Resort-Style Villa Pool Walk to Beach|8|11||20|private|5 min walk|10|1|Ocean Park|18.451785|-66.040642|120000000/119060000/119052900/119052872/431c5564.jpg|single|
3516045||Mar 6-12|6876|6752|8BR House - Perfect for Groups & Families - Wi-Fi|8|8||16|unknown|10 min walk|8.0|1|Condado|18.451988|-66.071908|97000000/96170000/96165300/96165207/14c69654.jpg|single|
5382375||Mar 6-12|17905|17577|Private Beachside House - 20 Guests & Pool||||24|unknown|12 min walk|||Ocean Park|18.449711|-66.037451|134000000/133640000/133639100/133639032/4cd6feb1.jpg|single|bedroom count not shown on card
83512938||Mar 6-12|6715|6715|9 Bedrooms Large home San Juan Santurce|7|7||||5 min drive|||Santurce|||84000000/83520000/83513000/83512938/297e22f9.jpg|single|listing page would not load for sleeps/coords
5309939||Mar 6-12|6343|6195|Vibrant Santurce Caribbean Escape - 7BR w/ Rooftop|7|7||14|none|2 min drive|8.4|5|Miramar|18.450364|-66.083367|133000000/132080000/132079500/132079447/8fdc39e4.jpg|single|
5490306||Mar 6-12|12835|12478|14 Guests - 2 Suites - 2 Min Beach - Private Pool|12|14||28|private|2 min walk|||Isla Verde|18.446792|-66.034635|137000000/136380000/136374100/136374058/w1440h647x0y0-e1cb553c.jpg|single|new listing; pairs of suites in same building as 4796528
4048343||Mar 6-12|7003|6929|GIVA-Green Island Villa just step away to beach!|7|8||15|unknown|walk to beach|10|1|Isla Verde|18.441847|-66.0256|107000000/106010000/106001300/106001226/c341b425.jpg|single|
4386569||Mar 6-12|3147|3147|Sleep13-Water Tank-Solar Panels & Pool Jacuzzi & Bbq- 5 Min to Airport & Beach|4|8||14|private|drive (5 min)|9.4|6|Carolina|18.42877|-66.005134|113000000/112260000/112256600/112256502/13d6c213.jpg|single|
4705153||Mar 6-12|6907|6854|Casa Saffra @ La Placita 4&5|5|7||14|shared|11 min walk|9.8|117|Santurce (La Placita)|18.449563|-66.070602|119000000/118930000/118926200/118926111/683dfd70.jpg|single|Casa Saffra building; pool listed as private but shared by building units 4705156/58
4863063||Mar 6-12|19793|19670|Boutique Hotel at La Placita (up to 24), Cisterns + Generator, Jacuzzi lounge|12|12||24|none|12 min walk|10|5|Santurce (La Placita)|18.450432|-66.071181|121000000/120840000/120839100/120839088/fc61a197.jpg|single|
5530168||Mar 6-12|5600|5550|Gorgeous 2 Unit Retreat 5BR home with Generator+Cistern+Pkg|5|9||15|none|13 min walk|||Santurce|18.450409|-66.063968|138000000/137710000/137704100/137704060/eb9af81b.jpg|single|new listing
4155219||Mar 6-12|3184|3184|Water tank 5 Min Airport & Beach Jacuzzi, BBQ-Kids Pool, Solar Panels|4|8||15|private|drive (5 min)|8.0|7|Carolina|18.427111|-65.999757|108000000/107990000/107985200/107985134/c834564d.jpg|single|
4696049||Mar 6-12|3225||Casa Canova - Duplex Full Home For 14PPL @San Juan|5|7||14|none|6 min drive|8.2|6|Santurce|18.446015|-66.053587|119000000/118730000/118721000/118720933/5c9400f5.jpg|single|
2321420||Mar 5-11|18164||Full-Service Villa [Driver, Chef, Pool, and 1/2 off Tours]|9|20||32|private|4 min walk|10|17|Ocean Park|18.450854|-66.042671|69000000/68030000/68022900/68022814/0fabc7b7.jpg|single|Mar 6 (Sat) check-in not allowed
5005287||Mar 5-11|14327||8BR Beach House w/ Pool, Sleeps 22, 4-Min Walk to Ocean Park Beach|8|13||22|private|4 min walk|10|7|Ocean Park|18.451328|-66.06087||single|not offered for Mar 6-12
5490305||Mar 5-11|9505||Isla Verde Penthouse - 2min to Beach - Sleeps 16|7|8||16|shared|2 min walk|10|3|Isla Verde|18.446573|-66.034475|137000000/136380000/136374100/136374051/fb04908c.jpg|single|not offered for Mar 6-12
3006211||Mar 5-11|6554||Mansion Laura - a master room for everyone.|7|7||14|private|drive|10|16|Guaynabo|18.395623|-66.118629|86000000/85950000/85944900/85944838/w537h683x244y0-f4c992a4.jpg|single|not offered for Mar 6-12
5552769||Mar 5-11|5318||Calle Loiza Getaway 1|7|10||20|private|9 min walk|||Santurce (Calle Loiza)|18.448552|-66.058075|139000000/138410000/138406300/138406267/w500h348x0y27-5cf4b809.jpg|single|sold out Mar 6-12; subset of 5552768
5268357||Mar 5-11|24396||Isla Verde Ocean Breeze - Private 2-Floor Villa|11|14||26|shared|walk to beach|||Isla Verde|18.446665|-66.034424|131000000/130610000/130600300/130600230/24f1f9cf.jpg|single|not offered for Mar 6-12
4816863||Mar 6-12|3090||Condado Art 4BR, Generator, Cistern, Free Parking|4|4||8|none|walk to beach (0.4 mi)|10|2|Condado|18.4516|-66.0674|121000000/120390000/120381600/120381528/0d2fed56.jpg|half|PAIR: same building as 4816857 / 4816862
4816857||Mar 6-12|3090||Walk to Condado Beach 4BR, Generator + Cistern|4|4||8|none|walk to beach (0.4 mi)|9.6|46|Condado|18.4516|-66.0669|121000000/120390000/120381600/120381511/43bc79a0.jpg|half|PAIR: same building as 4816863 / 4816862
4816862||Mar 6-12|3090||Art-Filled Condado 4BR, Generator, Walk to Beach|4|4||8|none|walk to beach (0.4 mi)|8.6|4|Condado|18.4516|-66.0674|121000000/120390000/120381600/120381526/5493f51d.jpg|half|PAIR: same building as 4816863 / 4816857
4705156||Mar 6-12|5313||Casa Saffra @ La Placita: Pool-Parking-Generator!|3|3||6|shared|walk to beach (0.4 mi to Condado)|9.2|39|Santurce (La Placita)|18.449708|-66.070645|119000000/118930000/118926200/118926121/3d8c0231.jpg|half|PAIR: same building as 4705158 / 4705153
4705158||Mar 6-12|5278||Hands Down La Placita BEST STAY!|3|3||6|shared|walk to beach (0.4 mi to Condado)|9.4|3|Santurce (La Placita)|18.449708|-66.070645|119000000/118930000/118926200/118926127/e5cdc1ae.jpg|half|PAIR: same building as 4705156 / 4705153
20150475|ha|Mar 6-12|6717||Ocean Park 4BDR+2BA Pool Terrace @ Riviera Villa|4|4|2|8|private|9 min walk|8.0|1|Ocean Park|18.45126|-66.05405|117000000/116480000/116477100/116477007/9a9dbde9.jpg|half|PAIR: with 20150473 (same villa)
20150473|ha|Mar 6-12|5709||Ocean Park 3BDR+2BA Hot Tub Terrace @ Riviera Villa|3|3|2|6|shared|9 min walk|10|1|Ocean Park|18.451311|-66.054045|117000000/116480000/116477100/116477003/9f185925.jpg|half|PAIR: with 20150475 (same villa)
4559483||Mar 6-12|5616||Villa Blanca: Private Pool - 3 Min Walk to Beach|4|6||10|private|5 min walk|9.6|10|Ocean Park|18.450739|-66.046567|116000000/115600000/115596900/115596840/e9837f8d.jpg|half|PAIR: sister of Villa Coco 4559482 (~250 m apart)
4559482||Mar 6-12|6421||Villa Coco: Private Pool - 5 Min Walk to Beach|4|5||10|private|5 min walk|6.8|3|Ocean Park|18.450159|-66.044425|116000000/115600000/115596900/115596828/5d9eb89a.jpg|half|PAIR: sister of Villa Blanca 4559483
3982036||Mar 6-12|3896||#1 - Charming Spanish Colonial Apartment - Miramar|4|4||8|none|drive (1 mi to Condado)|9.6|5|Miramar|18.455314|-66.08256|105000000/104500000/104500000/104499929/112c05d0.jpg|half|PAIR: with #2 3989788 (same host, ~250 m)
3989788||Mar 6-12|4687||#2 - Charming Spanish Colonial Apartment - Miramar|4|4||8|none|drive (1 mi to Condado)|10|1|Miramar|18.453031|-66.080982|105000000/104820000/104818400/104818344/3b40436a.jpg|half|PAIR: with #1 3982036
3258276||Mar 6-12|3841||Apartment 1: Condado 3BR with 2 bathrooms|3|3|2|7|none|walk to beach|9.2|30|Condado|18.453744|-66.062292|92000000/91360000/91353200/91353118/b50e5b56.jpg|half|PAIR: same building as 3156055
3156055||Mar 6-12|4969||APARTMENT 3 - Stunning 3-Bedroom Beachside Apartment|3|3||7|none|walk to beach|9.6|26|Condado|18.453745|-66.062292|90000000/89880000/89870600/89870530/a52a5dcf.jpg|half|PAIR: same building as 3258276
3947287|ha|Mar 6-12|3221||Beachfront Bliss, Close to Everything, Beach & Dining|3|4||8|shared|2 min walk|9.4|84|Isla Verde|18.442884|-66.022314|30000000/29490000/29487300/29487212/bde88fca.jpg|half|PAIR: same host/complex as 3644704 (~130 m)
3644704|ha|Mar 6-12|3280||Tropical Family Retreat, Spacious, Walk to Dining & Bars|3|6||8|shared|2 min walk|9.4|117|Isla Verde|18.442765|-66.023572|30000000/29490000/29482900/29482842/fd295f3a.jpg|half|PAIR: same host/complex as 3947287
9688878|ha|Mar 6-12|3273||Family Retreat, Direct on beach, Pool & Ocean View|3|8|||shared|beachfront|9.4|23|Isla Verde|18.443357|-66.02488|79000000/78330000/78320600/78320556/208b3257.jpg|half|near 3947287/3644704
4279041|ha|Mar 6-12|5395||The Coral - Private Pool - 4BR Gated Community - Isla Verde|4|4|3.5|6|private|8 min walk|10|82|Isla Verde|18.443793|-66.02958|20000000/19690000/19683300/19683204/e228e5c0.jpg|half|
4233638||Mar 6-12|3120||Villa Maria Hidden Gem in Miramar - Generator, Cistern, Parking|3|3||6|none|drive|10|2|Miramar|18.45469|-66.081049|110000000/109630000/109629300/109629225/3cdb810e.jpg|half|PAIR: same building as 4233639
4233639||Mar 6-12|2622||Villa Corazon Hidden Gem in Miramar - Generator, Cistern, Parking|3|3||6|none|drive|10|4|Miramar|18.454697|-66.081067|110000000/109630000/109629300/109629228/5f921562.jpg|half|PAIR: same building as 4233638
5307552||Mar 6-12|5033||5 Bedroom Pool Villa Walk to Beach with Solar Backup|5|5||10|private|walk to beach (0.7 mi)|9.8|47|Ocean Park|18.447784|-66.042681|133000000/132040000/132030900/132030849/2039a61f.jpg|half|sleeps 10
2379587||Mar 6-12|5235||Welcome to your Mediterranean Villa in the Caribbean|5|6||12|private|walk to beach|9.8|120|Isla Verde|18.444607|-66.035685|70000000/69570000/69564900/69564888/w750h1080x0y127-f924649c.jpg|half|sleeps 12
4972159||Mar 6-12|5457||Condado 4BR - 2 Apartments + Private Rooftop|4|9||12|none|walk to beach (0.3 mi)|10|2|Condado|18.453954|-66.074925|124000000/123270000/123261100/123261015/a0ffd2a3.jpg|half|sleeps 12
3967335||Mar 6-12|2963||Oceanview 4-Bedroom Penthouse on Condado Beach + Open Terrace|4|4||8|none|10 min walk|9.0|11|Condado|18.45562|-66.06412|105000000/104270000/104264800/104264722/50a5f02b.jpg|half|
"""
def num(s, f=float):
    return f(s) if s not in ("", None) else None
out = []
for line in ROWS.strip().splitlines():
    (id_, suf, dates, total, alt, name, br, beds, baths, sleeps, pool, beach, rating, reviews,
     area, lat, lng, img, kind, note) = line.split("|")
    other = "Mar 5-11" if dates == "Mar 6-12" else "Mar 6-12"
    pn = "6-night total from VRBO search card, 'All fees included' (excludes taxes)"
    if alt: pn += f"; {other} total ${int(alt):,}"
    if note: pn += f"; {note}"
    out.append({
        "source": "vrbo", "id": id_, "url": f"https://www.vrbo.com/{id_}{suf}", "name": name, "area": area,
        "lat": num(lat), "lng": num(lng), "total": num(total, int), "price_note": pn, "dates": dates,
        "bedrooms": num(br, int), "beds": num(beds, int), "baths": num(baths), "sleeps": num(sleeps, int),
        "pool": pool, "beach": beach, "rating": num(rating), "reviews": num(reviews, int),
        "photo": (IMG + img) if img else None, "kind": kind,
        "alt_total": {other: int(alt)} if alt else None,
    })
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "vrbo_raw.json")
with open(path, "w") as f: json.dump(out, f, indent=1, ensure_ascii=False)
print(len(out), "written;", sum(o["kind"] == "single" for o in out), "single,", sum(o["kind"] == "half" for o in out), "half")

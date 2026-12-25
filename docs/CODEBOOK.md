# Codebook: party blocs and coalitions

The bloc labels are a judgement made by this project, not an official or neutral fact. Other scholars classify some of these parties differently. Change them in `PARTY_TO_BLOC` in `scripts/build_knesset_blocs.py`, then run that script.

## Two different meanings of "bloc"

| Table | Meaning |
|---|---|
| `explore_knesset_blocs`, `lab_knesset_blocs_coalition` | Ideological family. Yisrael Beiteinu counts as Right & National-Religious in every election. |
| `lab_cities_knesset25` | Political camp in the November 2022 election. The Netanyahu camp is Likud, Religious Zionism, Shas and UTJ. The opposing camp is Yesh Atid, National Unity, Yisrael Beiteinu, Labor and Meretz. |

Do not compare the two: Yisrael Beiteinu is on the right in the first and in the anti-Netanyahu camp in the second.

The election table by locality, `explore_knesset_localities`, uses a third set of blocs, listed in `data/columns.csv`. Its build script is missing, so the lists were recovered from `data/lab/explore_knesset_parties_k18_k26.json`: the party shares add up to the bloc in every authority, to the second decimal. The Religious Zionism column also holds lists that won no seats: The Jewish Home (2022), Otzma Yehudit (2020 and September 2019), New Right (April 2019) and Otzma LeYisrael (2013). Zehut (April 2019) is in no column. The Jewish Home and Otzma Yehudit were checked against the Central Elections Committee's figures for single towns, and Otzma LeYisrael against its published result in Qiryat Arba.

## Locality types

`Locality Type` in `explore_knesset_localities` is set by `scripts/build_locality_types.py`. An authority gets the first type that fits, and keeps it for every election.

| Type | Authorities | Rule |
|---|---|---|
| High Haredi Vote (≥40% in 2022) | 12 | Shas and United Torah Judaism together won at least 40% of valid votes in 2022 |
| Arab & Druze Localities | 84 | Arab, Druze, Bedouin and Circassian authorities |
| High-Immigration Towns (≥15% since 1990) | 42 | At least 15% of residents in 2022 immigrated since 1990, from any country (CBS, *Local Authorities in Israel 2022*, publication 1957) |
| Other: Center, Jerusalem & Haifa | 52 | Tel Aviv, Central, Jerusalem and Haifa districts |
| Other: North & South | 45 | Northern (with the Golan) and Southern districts |
| Other: Judea & Samaria | 16 | Judea and Samaria Area, in the name the CBS uses |

Things to know when using it:

- The three "Other" types hold what is left after the first three. They are not whole districts: Haifa and Be'er Sheva are High-Immigration Towns.
- The first type describes how a place voted, not who lives there. It includes Jerusalem and Bet Shemesh. Do not use it to show that such places vote for Haredi parties.
- Four High-Immigration Towns (Ari'el, Efrat, Qazrin and Qiryat Arba) are in the Golan or in Judea and Samaria.
- Districts come from the sub-district code in the government localities register (data.gov.il), read on 25 December 2026. All 113 agree with the CBS file on local authorities for 2021.
- The immigration list was compared with the same CBS file. In 2021 it fits every authority except Tel Aviv-Yafo (14.4%), which passed 15% in 2022.

## Coalition size

`Inaugural Coalition Seats` is the number of Knesset members in coalition factions when the government was sworn in. It is not the number of votes in the confidence vote.

For the 26th Knesset (10 December 2026) the figure is 54: Yashar 27 (21 elected plus 6 who left Bennett's faction), Democrats 8, Yisrael Beiteinu 7, United Torah Judaism 7 and Yesh Atid 5. The government won the vote 58-50. The figure comes from press reports, because no official count was found.

## Party classification

Names are in lower case, as the script matches them.

| Bloc | Lists |
|---|---|
| Right & National-Religious | herut, gahal, likud, likud beiteinu, likud beitenu, general zionists, liberal party, fighters list, hamerkaz hahofshi, shlomtzion, tehiya, tzomet, moledet, morasha, kach, ometz, tami, mizrahi, hapoel hamizrahi, national religious front, national religious party, united religious front, the jewish home, national union, union of right-wing parties, yamina, religious zionist party, religious zionism & zehut, otzma yehudit, new hope, yisrael ba-aliya, yisrael beiteinu, yisrael beitenu |
| Center | progressive party, independent liberals, wizo, yemenite association, sephardim and oriental communities, national list, dash, plato sharon, shinui, telem, יחד-yahad-1984, דחי-yahad-1984, third way, center party, kadima, gil, yesh atid, hatnua, kulanu, blue and white, national unity party, yashar!, be'yahad (together) |
| Left & Labor | mapai, mapam, labor unity, alignment, rafi, labor party, one israel, zionist union, labor-gesher, labor-gesher-meretz, am ehad, haolam hazeh, moked, sheli, ratz, meretz, democratic union, the democrats |
| Haredi (Ultra-Orthodox) | agudat yisrael, poalei agudat yisrael, religious torah front, degel hatorah, united torah judaism, shas |
| Arab & Non-Zionist Lists | democratic list of nazareth, democratic list for israeli arabs, agriculture and development, progress and work, progress and development, shituf ve-ahva, arab list for bedouins and villagers, arab democratic party, progressive list for peace, maki, rakah, hadash, hadash - ta'al, hadash-ta'al, balad, ra'am, ra'am - balad, ra'am-ta'al, ra-am ta-al, united arab list, united arab list (ra'am), joint list, the joint list |

## General trust

`social_trust` is the CBS "general trust" indicator for people aged 20 and over. The matching question in the CBS Social Survey (question 10.170 in 2020 and 2021) is: "In general, can you trust most people or do you have to be wary of them?" The tables show the share who chose the first answer.

## Constant prices and vacancies

- `Real` wages are in January 2011 prices (CBS, *Monthly Bulletin of Labour Statistics*, Table 1.1).
- The job vacancy rate is unfilled jobs divided by filled and unfilled jobs together (Bank of Israel Annual Report 2024, chapter 5; Ministry of Labor, April 2023). The CBS survey covers businesses with five or more employee jobs.

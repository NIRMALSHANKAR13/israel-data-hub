# Codebook: party blocs and coalitions

The bloc labels are a judgement made by this project, not an official or neutral fact. Other scholars classify some of these parties differently. Change them in `PARTY_TO_BLOC` in `scripts/build_knesset_blocs.py`, then run that script.

## Two different meanings of "bloc"

| Table | Meaning |
|---|---|
| `explore_knesset_blocs`, `lab_knesset_blocs_coalition` | Ideological family. Yisrael Beiteinu counts as Right & National-Religious in every election. |
| `lab_cities_knesset25` | Political camp in the November 2022 election. The Netanyahu camp is Likud, Religious Zionism, Shas and UTJ. The opposing camp is Yesh Atid, National Unity, Yisrael Beiteinu, Labor and Meretz. |

Do not compare the two: Yisrael Beiteinu is on the right in the first and in the anti-Netanyahu camp in the second.

The election table by locality, `explore_knesset_localities`, uses a third set of blocs. Its build script is missing, so the parties in each bloc were worked out by comparing the national sum of the table with the results of each list (within 0.7 percentage points in all nine elections). They are listed in `data/columns.csv` and still need the author's confirmation.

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

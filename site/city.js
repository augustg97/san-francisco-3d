// The wider city: key buildings of Nob Hill, the Tenderloin, Chinatown and the Financial District, and the neighborhood pages.
{
const W = (t, p) => [t + ', Wikipedia', 'https://en.wikipedia.org/wiki/' + p];
Object.assign(SRC, {
  bbmtc: ['San Francisco-Oakland Bay Bridge, Metropolitan Transportation Commission (2026)', 'https://mtc.ca.gov/operations/programs-projects/bridges/san-francisco-oakland-bay-bridge'],
  bbtoll: ['Toll schedule for toll bridges, Bay Area Toll Authority Resolution 184 (2024)', 'https://bayareafastrak.org/en/common/docs/BATA-Resolution-0184_approved-2024.pdf'],
  bbfhwa: ['Two Bay Area Bridges, Federal Highway Administration', 'https://highways.dot.gov/highway-history/general-highway-history/rambler/two-bay-area-bridges-golden-gate-and-san-francisco'],
  bbab: ['Original San Francisco Bay Bridge, American Bridge', 'https://americanbridge.net/featured-projects/original-san-francisco-bay-bridge'],
  bbst: ['San Francisco-Oakland Bay Bridge (West), Structurae', 'https://structurae.net/structures/san-francisco-oakland-bay-bridge-west'],
  bbwiki: ['San Francisco–Oakland Bay Bridge, Wikipedia', 'https://en.wikipedia.org/wiki/San_Francisco%E2%80%93Oakland_Bay_Bridge'],
  bblights: ['The Bay Lights to return Friday, March 20, 2026, Illuminate', 'https://illuminate.org/2026/02/19/the-bay-lights-to-return-friday-march-20-2026/'],
  bblights2: ['The Bay Lights come back on tonight, Illuminate press page, March 20, 2026', 'https://illuminate.org/press/the-bay-lights-come-back-on-tonight-after-three-year-hiatus'],
  s1080: ['Planning Department file 2006.0431, 1080 Sutter (2011)', 'https://commissions.sfplanning.org/cpcpackets/2006.0431C.pdf'],
  s1080b: ['1080 Sutter, SocketSite', 'https://socketsite.com/archives/tag/1080-sutter-street'],
  s1080c: ['Blanc by Stanley Saitowitz, Curbed SF, Jan 4, 2017', 'https://sf.curbed.com/2017/1/4/14171120/saitowitz-blanc-1080-sutter-condo'],
  s1080d: ['Blanc, JS Sullivan Development', 'https://js-sullivan.com/development/blanc'],
  sftacc: ['Accenture renews at Salesforce Tower, The Registry, Dec 26, 2026', 'https://news.theregistrysf.com/accenture-renews-51000-sqft-at-salesforce-tower-as-legacy-tenants-lock-in-san-francisco-trophy-space'],
  sftzy: ['Flux and Zyphra lease in San Francisco, The Real Deal, Mar 24, 2026', 'https://therealdeal.com/san-francisco/2026/03/24/flux-zyphra-the-latest-ai-firms-to-lease-in-san-francisco'],
  tapw: W('Transamerica Pyramid', 'Transamerica_Pyramid'), tap26: ['Transamerica Pyramid Center tops 126,000 square feet leased in 2026, CRE Daily, Sept 30, 2026', 'https://finance.yahoo.com/real-estate/articles/transamerica-pyramid-center-tops-126k-170317736.html'],
  floodm: W('James C. Flood Mansion', 'James_C._Flood_Mansion'), fairm: W('Fairmont San Francisco', 'Fairmont_San_Francisco'),
  mark100: ['Mark Hopkins marks 100 years, SF Wall, Dec 2026', 'https://sfwall.com/news/intercontinental-mark-hopkins-celebrates-100th-anniversary-on-nob-hill-ahead-of-30-million-sale-and-2027-renovation'],
  hunt: W('Huntington Hotel (San Francisco)', 'Huntington_Hotel_(San_Francisco)'), hunt2: ['Huntington Hotel officially reopens, ABC7, Mar 2026', 'https://abc7news.com/post/iconic-huntington-hotel-san-francisco-officially-reopens/18668962'], hunt3: ['Inside the reopened Huntington, SF Standard, Apr 8, 2026', 'https://sfstandard.com/2026/04/08/huntington-hotel-sf-reopens'],
  gracen: ['Special announcement, Grace Cathedral, Aug 21, 2026', 'https://gracecathedral.org/2026/08/21/special-announcement-from-grace-cathedral'], gracep: ['Announcing our new provost, Grace Cathedral, Nov 13, 2026', 'https://gracecathedral.org/2026/11/13/congregation-update-announcing-our-new-provost'],
  huntpk: W('Huntington Park (San Francisco)', 'Huntington_Park_(San_Francisco)'), huntpk2: ['Huntington Park marker, Historical Marker Database', 'https://www.hmdb.org/m.asp?m=63532'], huntpk3: ['Colton House, Pacific Coast Architecture Database', 'https://pcad.lib.washington.edu/building/16605'], huntpk4: ['Huntington Park, hours and park score, Project SF, 2026', 'https://projectsf.com/listings/huntington-park/'],
  masonic: W('SF Masonic Auditorium', 'SF_Masonic_Auditorium'), barn: W('San Francisco Cable Car Museum', 'San_Francisco_Cable_Car_Museum'), compton: W("Compton's Cafeteria riot", 'Compton%27s_Cafeteria_riot'),
  glide: W('Glide Memorial Church', 'Glide_Memorial_Church'), cadil: W('Cadillac Hotel (San Francisco)', 'Cadillac_Hotel_(San_Francisco)'), tlmus: ['Tenderloin Museum', 'https://www.tenderloinmuseum.org/'],
  hib: W('Hibernia Bank Building', 'Hibernia_Bank_Building_(San_Francisco)'), warf: W('Warfield Theatre', 'Warfield_Theatre'), warf2: ['A Market Street building packed with new tenants, SF Standard via CAST, 2026', 'https://cast-sf.org/the-san-francisco-standard-a-market-street-building-is-packed-with-new-tenants-none-of-them-are-tech'],
  ggt: W('Golden Gate Theatre', 'Golden_Gate_Theatre'), gamh: W('Great American Music Hall', 'Great_American_Music_Hall'), hilt: W('Hilton San Francisco Union Square', 'Hilton_San_Francisco_Union_Square'),
  hilt2: ['Hilton and Parc 55 sold, SF Chronicle, Nov 2025', 'https://sfchronicle.com/sf/article/downtown-hotels-sold-parc-55-hilton-21201573.php'], cur: W('Curran Theatre', 'Curran_Theatre'), cur2: ['San Francisco Giants buy the Curran, KQED, Dec 2025', 'https://kqed.org/arts/13985050/curran-theatre-sale-san-francisco-giants'],
  act: W('American Conservatory Theater', 'American_Conservatory_Theater'), floodb: ['Flood Building', 'https://floodbuilding.com/office.html'],
  oldst: ['Old St. Mary’s Church, NoeHill', 'https://noehill.com/sf/landmarks/sf002.asp'], chmap: ['Chinatown walking tour, Chinese Historical Society of America', 'https://chsa.org/wp-content/uploads/2022/08/CHSA-ChinatownWalkingTourMap.pdf'], apchin: ['How Chinatown rebuilt after 1906, Associated Press', 'https://apnews.com/1250e5edab74f517bdf042050c36397b'],
  phone: ['Chinese Telephone Exchange, FoundSF', 'http://foundsf.org/?oldid=21485&title=Chinese_Telephone_Exchange'], phone2: ['California Star site, NoeHill', 'https://noehill.com/sf/landmarks/cal0085.asp'],
  cam: ['Donaldina Cameron House, NoeHill', 'https://noehill.com/sf/landmarks/sf044.asp'], cam2: ['Tien Fuh Wu Way, KQED, 2026', 'https://kqed.org/arts/13986831/tien-fuh-wu-way-street-renaming-joice-sauter-cameron-house'], camw: W('Donaldina Cameron', 'Donaldina_Cameron'),
  tinh: W('Tin How Temple', 'Tin_How_Temple'), chosp: ['Our history, Chinese Hospital', 'https://chinesehospital-sf.org/history'], chsaw: W('Chinese Historical Society of America', 'Chinese_Historical_Society_of_America'),
  psq: W('Portsmouth Square', 'Portsmouth_Square'), psq2: ['Portsmouth Square Improvement Project, SF Rec and Park', 'https://recpark.sf.gov/1166/Portsmouth-Square-Improvement-Project'], psq3: ['Portsmouth Square construction update, SF Rec and Park', 'http://recpark.sf.gov/m/newsflash/Home/Detail/3203'],
  ihot: W('International Hotel (San Francisco)', 'International_Hotel_(San_Francisco)'), ggfc: W('Golden Gate Fortune Cookie Company', 'Golden_Gate_Fortune_Cookie_Company'), chcw: W('Chinatown, San Francisco', 'Chinatown,_San_Francisco'),
  cphc: ['$76 million rebuild of the Chinatown Public Health Center, Office of the Mayor, July 2026', 'https://sf.gov/news-mayor-lurie-breaks-ground-on-76-million-modernization-of-public-health-center-in-chinatown'],
  fugz: ['Fugazi Bank Building, NoeHill', 'https://noehill.com/sf/landmarks/sf052.asp'], mexch: W('Merchants Exchange Building', 'Merchants_Exchange_Building_(San_Francisco)'), mexch2: ['Clint Reilly lands $50 million refinancing, CommercialSearch', 'https://commercialsearch.com/news/clint-reilly-lands-50m-refi-for-san-francisco-asset'],
  bcal: W('Bank of California Building', 'Bank_of_California_Building_(San_Francisco)'), millsw: W('Mills Building and Tower', 'Mills_Building_and_Tower'), pacx: W('Pacific Exchange', 'Pacific_Exchange'), fedr: W('Old Federal Reserve Bank Building', 'Old_Federal_Reserve_Bank_Building_(San_Francisco)'),
  embw: W('Embarcadero Center', 'Embarcadero_Center'), hyr: W('Hyatt Regency San Francisco', 'Hyatt_Regency_San_Francisco'), hyr2: ['Blackstone buys the Hyatt Regency, The Real Deal, June 24, 2026', 'https://therealdeal.com/san-francisco/2026/06/24/blackstone-buys-hyatt-regency-in-san-francisco/'], hyr3: ['Blackstone lists the Hyatt Regency, The Real Deal, Aug 3, 2026', 'https://therealdeal.com/san-francisco/2026/08/03/blackstone-lists-san-francisco-hyatt-regency-hotel'],
  emp: ['Groundbreaking on the $40 million Embarcadero park, Local News Matters, Dec 15, 2026', 'https://localnewsmatters.org/2026/12/15/reimagining-the-waterfront-san-francisco-breaks-ground-on-40m-embarcadero-park'],
  fer: W('San Francisco Ferry Building', 'San_Francisco_Ferry_Building'), fer2: ['Lucania at the Ferry Building, SFGATE, 2026', 'https://sfgate.com/food/article/lucania-ferry-building-sf-22542427.php'], fer3: ['The Ferry Building in an extreme earthquake, SF Chronicle via Yahoo', 'https://yahoo.com/news/articles/san-franciscos-ferry-building-could-120000596.html'],
  mar: W('One Maritime Plaza', 'One_Maritime_Plaza'), mar2: ['Ropes & Gray moves its San Francisco office, Apr 2026', 'https://ropesgray.com/en/news-and-events/news/2026/04/ropes-gray-marks-next-chapter-in-bay-area-with-san-francisco-offic'],
  c101s: ['Sidley moves to 101 California, Feb 2026', 'https://sidley.com/en/newslanding/newpressreleases/2026/02/sidley-moves-to-new-52755-sf-office-in-iconic-san-francisco-t'],
  sent: W('Columbus Tower', 'Columbus_Tower_(San_Francisco)'), sent2: ['Coppola pledges landmark tower as collateral, The Real Deal, Nov 26, 2025', 'https://therealdeal.com/san-francisco/2025/11/26/francis-ford-coppola-puts-up-landmark-sf-tower-as-debt-collateral'], hotal: W('Hotaling Building', 'Hotaling_Building'), pal: W('Palace Hotel, San Francisco', 'Palace_Hotel,_San_Francisco'),
  c650: W('650 California Street', '650_California_Street'), c50: W('50 California Street', '50_California_Street'), tlw: W('Tenderloin, San Francisco', 'Tenderloin,_San_Francisco'), nobw: W('Nob Hill, San Francisco', 'Nob_Hill,_San_Francisco'), fidiw: W('Financial District, San Francisco', 'Financial_District,_San_Francisco'),
  ut: ['National Register nomination, Uptown Tenderloin Historic District (2008)', 'https://npgallery.nps.gov/AssetDetail/NRIS/08001407'], pim: ['Historic resource records, San Francisco Planning (DataSF)', 'https://sfplanninggis.org/pim/'], dem: ['Terrain, U.S. Geological Survey 3D Elevation Program', 'https://www.usgs.gov/3d-elevation-program']
});
Object.assign(PH, {"baybr": ["The western spans from above the Embarcadero, August 2022", "InvadingInvader", "CC BY-SA 4.0", "Bay_Bridge_2022.jpg"], "grace": ["Grace Cathedral", "Dale Cruse", "CC BY 2.0", "Grace_Cathedral1.jpg"], "flood": ["Flood Mansion, now the Pacific-Union Club, 2021", "Frank Schulenburg", "CC BY-SA 4.0", "James_C._Flood_Mansion_in_July_2021-01455.jpg"], "fairmont": ["The Fairmont Hotel", "Supercarwaar", "CC BY-SA 4.0", "Fairmont_Hotel,_San_Francisco.jpg"], "markhop": ["Mark Hopkins Hotel, 2009", "Bobak Ha'Eri", "CC BY 3.0", "2009-0722-MarkHopkinsHotel.jpg"], "markold": ["The Mark Hopkins mansion on this spot, 1890s", "Unknown photographer", "Public domain", "Mark_Hopkins_mansion,_California_Street,_1890s.jpg"], "hunting": ["Huntington Hotel, 2009", "Bobak Ha'Eri", "CC BY 3.0", "2009-0722-HuntingtonHotel.jpg"], "barn": ["The cable car barn at Washington and Mason", "Jaredzimmerman", "CC BY-SA 4.0", "Exterior_of_the_Ferries_and_Cliff_House_Railway_Co._Building_Constructed_in_1887.jpg"], "barnin": ["The winding wheels that pull every cable", "Christian Mehlführer", "CC BY 3.0", "Cable_Car_Power_House_MC.jpg"], "masonic": ["The Masonic, California Street", "Dale Cruse", "CC BY 2.0", "Masonic_Temple1.jpg"], "compton": ["Plaques for the 1966 riot at Turk and Taylor, 2026", "Rojikku", "CC BY 4.0", "Compton_Cafeteria_riot_Plaque_2026.jpg"], "glide": ["Glide Memorial Church", "Figlinus", "CC BY-SA 4.0", "Glide_Memorial_Church.jpg"], "cadillac": ["Cadillac Hotel on a postcard, about 1913", "Souvenir Publishing Co.", "Public domain", "Cadillac_Hotel,_San_Francisco.png"], "hibernia": ["Hibernia Bank, 2017", "Beyond My Ken", "CC BY-SA 4.0", "2017_Hibernia_Bank_1_Jones_Street.jpg"], "warfield": ["The Warfield’s marquee on Market Street", "Andreas Praefcke", "CC BY 3.0", "San_Francisco_Warfield.jpg"], "ggate": ["Golden Gate Theatre, 2017", "Beyond My Ken", "CC BY-SA 4.0", "2017_Golden_Gate_Theatre.jpg"], "hilton": ["Hilton San Francisco Union Square", "Eric in SF", "CC BY-SA 3.0", "Hilton_San_Francisco_and_Towers.jpg"], "rembe": ["Toni Rembe Theater at night, November 2025", "9yz", "CC BY-SA 4.0", "Toni_Rembe_Theater_Night,_Nov._2025.jpg"], "waverly": ["Temple balconies on Waverly Place", "Michiel1972", "CC BY-SA 3.0", "San_Francisco_-_Waverly.jpg"], "chsa": ["Inside the Chinese Historical Society museum", "Go Card USA Smart Destinations", "CC BY-SA 2.0", "Chinese_Historical_Society_of_America,_San_Francisco.jpg"], "ports": ["Portsmouth Square before the rebuild, 2008", "BrokenSphere", "CC BY-SA 4.0", "Portsmouth_Square_1.JPG"], "ports1850": ["Portsmouth Square, 1850", "Unknown artist", "Public domain", "CF1850_PORTSMOUTH_SQUARE,_SAN_FRANCISCO.jpg"], "ihotel": ["Protesters in front of the International Hotel, 1977", "Nancy Wong", "CC BY-SA 3.0", "Protesters_in_front_of_the_International_Hotel.jpg"], "pyramid": ["Transamerica Pyramid, 2023", "HRVdriveblue4449", "CC BY 4.0", "Transamerica_Pyramid_2023.jpg"], "c555p": ["555 California Street, 2021", "Dead.rabbit", "CC BY-SA 4.0", "555_California_Street_May_2021.jpg"], "heart": ["Transcendence, the “Banker’s Heart”, 2009", "Dgies", "CC BY-SA 3.0", "Transcendence_-_The_Banker's_Heart.JPG"], "bofcal": ["Bank of California and its 1967 tower, 2022", "Dead.rabbit", "CC BY-SA 4.0", "Bank_of_California_Building_San_Francisco_wide.jpg"], "mexch": ["The California Street door, 2017", "Douglaswth", "CC BY-SA 4.0", "465_California_St_-_Merchants_Exchange_Building.jpg"], "embar": ["The Embarcadero Center towers, picked out in color", "Leonard G.", "Public domain", "EmbarcaderoCenterHighlight.jpg"], "ferry": ["Ferry Building from the Hyatt Regency, July 2026", "Daniel Lu", "CC BY-SA 4.0", "Ferry_Building_San_Francisco_from_Hyatt_Regency_with_R-Evolution_and_Bay_Bridge_2026_dllu.jpg"], "ferry1908": ["The Ferry Building by night, 1908", "Willard Worden", "Public domain", "Willard_Worden,_Ferry_Building_by_night,_San_Francisco,_1908.jpg"], "mills": ["Mills Building, 2022", "Dead.rabbit", "CC BY-SA 4.0", "Mills_Building_wide.jpg"], "fedres": ["The Sansome Street front, 2019", "Frevi", "CC BY-SA 4.0", "NRIS_89000009_San_Francisco_Federal_Reserve_Bank_-_Sansome_St_Elevation.jpg"], "pacex": ["The Pine Street front and Stackpole’s figures, 2008", "Binksternet", "Public domain", "Pacific_Exchange_301_Pine.jpg"], "sentinel": ["Sentinel Building, 2016", "Dllu", "CC BY-SA 4.0", "Columbus_Tower,_916_Kearny_St,_San_Francisco.jpg"], "c101p": ["101 California, 2021", "Dead.rabbit", "CC BY-SA 4.0", "101_California_Street_2021.jpg"], "palace": ["The Palace and Lotta’s Fountain, 2008", "Centpacrr", "CC BY-SA 3.0", "Palace_Hotel_and_Lotta's_Fountain.jpg"], "palfire": ["The first Palace Hotel burning, April 18, 1906", "Pillsbure Picture Co.", "Public domain", "Palace_Hotel_Fire_April_18,_1906.jpg"], "palcourt": ["The Garden Court, 2017", "Dllu", "CC BY-SA 4.0", "Garden_Court_at_the_Palace_Hotel,_San_Francisco_2.jpg"], "sft18": ["Salesforce Tower, finished, 2018", "Leijurv", "CC BY-SA 4.0", "Salesforce_Tower_Completed_2018.jpg"], "hotaling": ["Hotaling Building, Jackson Street", "Brendan Riley", "CC BY-SA 2.0", "HotalingComplex.jpg"], "tender": ["Residential hotels in the Uptown Tenderloin, 2012", "Smallbones", "CC0", "UptownTenderloin_SF.JPG"], "china1903": ["Chinatown at midnight, 1903, before the fire", "Willard Worden", "Public domain", "Willard_Worden,_Midnight_in_Chinatown,_San_Francisco,_1903.jpg"], "chinawash": ["Washington Street in Chinatown, 2013", "Howard61313", "Public domain", "Washington_Street_in_Chinatown,_San_Francisco.JPG"], "fidi": ["California Street through the Financial District, 2006", "Daniel Schwen", "CC BY-SA 2.5", "SF_California_Street_USA.jpg"], "nobview": ["Cable cars climbing Nob Hill", "Aude", "CC BY-SA 2.5", "Nob_hill_view.jpg"], "oldstm": ["Old St. Mary’s, California and Grant, 2012", "Pierre André", "CC BY-SA 4.0", "Chinatown,_San_Francisco_Old_Saint_Mary's_Cathedral_(2).jpg"], "sing": ["Sing Chong Building, 2018", "mliu92", "CC BY-SA 2.0", "Sing_Chong_building,_Chinatown_San_Francisco_(33847292538).jpg"], "phonein": ["Inside the telephone exchange, on a 1945 postcard", "Unknown photographer", "Public domain", "1945-09-10_Interior_Chinese_telephone_exchange,_San_Francisco,_Calif_A.jpg"], "phone1918": ["Operators at the Chinatown exchange, 1918", "Unknown photographer", "Public domain", "Chinese_Telephone_Exchange,_San_Francisco,_California,_1918.jpg"], "cbank": ["The exchange building as a bank", "Daniel Hartwig", "CC BY 2.0", "Telephone_Exchange_(5402029672).jpg"], "maritime": ["One Maritime Plaza, 2025", "Matt Joseph", "CC BY-SA 4.0", "2025-11-09_-_One_Maritime_Plaza_(FKA_Alcoa_Building)_in_San_Francisco_US.jpg"], "gamh": ["Great American Music Hall, 2012", "JCruzTheTruth", "CC BY-SA 4.0", "The_Great_American_Music_Hall,_exterior,_San_Francisco_(September_2012)_2.jpg"], "curran": ["Curran Theatre, 2017", "Beyond My Ken", "CC BY-SA 4.0", "2017_Curran_Theatre_445_Geary_Street.jpg"], "camkids": ["Children on the steps of the mission house, 1908", "Louis J. Stellman", "Public domain", "Donaldina_Cameron,_group_of_children_at_the_Occidental_Board_Presbyterian_Mission_House.png"]});
const HH = { pyramid: 260, ferryb: 75, gracec: 53, baybr: 157 }, P = (id, name, ad, at, ph, f) => PLACES.push({ id, name, ad, at, ph, f, d: -1, side: 'R', hh: HH[id] });

/* ---- Nob Hill ---- */
P('blanc', '1080 Sutter (Blanc)', '1080 Sutter', '0279057', [], [
  ['design', 'Stanley Saitowitz of Natoma Architects designed these 35 homes as a white brick building with deep, regular window bays, a flat modern answer to the bay-windowed apartment houses around it. Leavitt Architecture was the architect of record and JS Sullivan the developer.', ['s1080', 's1080c', 's1080d']],
  ['design', 'It stands 105 feet 6 inches tall on a 7,000-square-foot lot where the zoning allows 130 feet. Thirty-five homes was the most the lot could hold. There is one level of parking below and a shared deck of 1,400 square feet on the roof.', ['s1080']],
  ['past', 'The site was a surface parking lot. The empty lot last sold on December 13, 2005, for $3.625 million.', ['s1080b']],
  ['past', 'The Planning Commission approved it on December 10, 2009, then asked for refinements. The January 2011 revision put a metal sunscreen on the 10th and 11th floors, thickened the edge of the roof, trimmed the windows by four inches, and moved the garage door to the downhill side to give the shops more room.', ['s1080']],
  ['money', 'Sales opened in September 2013 from about $680,000, and the building was finished in March 2014. Its homes and shops are now assessed at $38.1 million together.', ['s1080b', 'roll']],
  ['now', 'Permits show $1.44 million of waterproofing, stucco repair and new roof deck in 2022, and a ground-floor shop fitted out in 2023.', ['permits']],
  ['city', 'It sits inside the Lower Nob Hill Apartment Hotel Historic District, 296 buildings put up mostly between 1906 and 1925. Being new, it does not count toward the listing.', ['lnh', 'pim']]]);
P('gracec', 'Grace Cathedral', '1100 California', '0246001', ['grace'], [
  ['past', 'This block belonged to the railroad banker Charles Crocker. After his mansion burned in 1906 the family gave the land to the Episcopal church. Work began in 1927, stopped for years at a time, and finished in 1964.', ['grace']],
  ['design', 'It looks like French Gothic stone, but it is reinforced concrete. The east doors are casts of Lorenzo Ghiberti’s Gates of Paradise in Florence, and there are two labyrinths to walk, one inside and one out.', ['grace']],
  ['city', 'The AIDS Interfaith Chapel holds an altarpiece by Keith Haring, among the last works he made.', ['grace']],
  ['now', 'The cathedral announced in August 2026 that Dean Malcolm Clemens Young is leaving. A new provost starts on January 3, 2027.', ['gracen', 'gracep']]]);
P('floodman', 'Flood Mansion', '1000 California', '0245001', ['flood'], [
  ['past', 'James C. Flood ran a saloon, then made a fortune in Nevada silver. Of all the mansions on Nob Hill, his is the only one that outlived 1906. The fire gutted it and left the walls.', ['floodm']],
  ['design', 'Augustus Laver built it between 1886 and 1888 of brown sandstone shipped from Connecticut. Willis Polk rebuilt the inside and added the curved wings for the Pacific-Union Club, which is still here.', ['floodm']],
  ['city', 'It has been a National Historic Landmark since 1966. The club is private and has no public hours.', ['floodm']]]);
P('fairmont', 'Fairmont Hotel', '950 Mason', '0244001', ['fairmont'], [
  ['past', 'The Reid Brothers’ hotel was nearly finished when the 1906 fire burned out the inside. Julia Morgan, who knew reinforced concrete, repaired the structure, and it opened in April 1907, a year after the earthquake.', ['fairm']],
  ['past', 'Delegates met here in 1945 while they drafted the United Nations Charter.', ['fairm']],
  ['city', 'The Tonga Room downstairs is a 1945 tiki bar around the hotel’s old swimming pool, with a band on a barge and indoor thunderstorms.', ['fairm']],
  ['design', 'The 22-story tower behind the old building was added in the early 1960s.', ['fairm', 'roll']],
  ['screen', 'It appears in Vertigo, and from 1983 its front played the St. Gregory in the television series Hotel.', ['fairm']],
  ['money', 'Assessed at $250 million.', ['roll']]]);
P('markh', 'Mark Hopkins Hotel', '999 California', '0255002', ['markhop', 'markold'], [
  ['past', 'Railroad founder Mark Hopkins died before the wooden palace his wife wanted here was finished in 1878. It became an art school and burned in 1906. The hotel took over the lot and his name.', ['mark']],
  ['past', 'In 1877 Eadweard Muybridge climbed the unfinished mansion’s tower and photographed the whole city in one panorama.', ['mark']],
  ['design', 'Weeks & Day, 1926: a central tower with two wings thrown forward, so that more rooms get the view.', ['mark']],
  ['city', 'The Top of the Mark opened on the 19th floor in 1939.', ['mark']],
  ['now', 'It turned 100 on December 4, 2026. Its owner is preparing a renovation in 2027.', ['mark100']]]);
P('huntington', 'The Huntington', '1075 California', '0254024', ['hunting'], [
  ['now', 'Closed since 2020, it reopened in March 2026 with 71 rooms and 72 suites. Flynn Properties and Highgate had bought its mortgage in 2023. The Big Four restaurant, named for the railroad barons, is back too.', ['hunt', 'hunt2', 'hunt3']],
  ['past', 'Weeks & Day built it in 1922 as apartments, and it became a hotel in 1924. It joined the National Register in September 2025.', ['hunt']],
  ['city', 'Huntington Park, across the street, is where Collis Huntington’s mansion stood until 1906.', ['hunt', 'nobw']]]);
P('masonicaud', 'The Masonic', '1111 California', '0253020', ['masonic'], [
  ['design', 'Albert Roller’s white marble temple opened in 1958. Emile Norman made the frieze outside and the huge mosaic window in the lobby, which holds gravel and soil from all 58 counties of California.', ['masonic']],
  ['city', 'It is still the seat of California’s Freemasons. Most nights Live Nation runs it as a concert hall.', ['masonic']]]);
P('cablebarn', 'Cable Car Barn and Museum', '1201 Mason', '0190005', ['barn', 'barnin'], [
  ['city', 'Every cable under every cable car in the city is pulled from this room. Go in, it is free, and stand on the balcony over the winding wheels. The signs above them say Hyde, California, Mason and Powell.', ['barn']],
  ['past', 'The Ferries and Cliff House Railway built it in 1887 and ran it on steam. The stub of the old smokestack is still at the back.', ['barn']],
  ['design', 'Downstairs you can look into the chamber where the cables turn and run out under Washington and Mason Streets.', ['barn']]]);

/* ---- Tenderloin ---- */
P('comptons', 'Site of Compton’s Cafeteria', '101 Taylor', '0339003', ['compton'], [
  ['past', 'One night in August 1966 a policeman grabbed a trans woman in the cafeteria on this corner, and she threw her coffee in his face. The room fought back, broke the windows and wrecked a police car. It was three years before Stonewall.', ['compton']],
  ['design', 'The building went up in 1907 as the Hotel Hyland, by the architect Abraham M. Edelman. Gene Compton’s ran on its ground floor from 1954 to 1972.', ['compton', 'ut']],
  ['city', 'It has been city landmark 307 since 2023, and the surrounding blocks are the Transgender District, recognized in 2017 as the first in the world.', ['lm', 'compton']]]);
P('glidech', 'Glide Memorial Church', '330 Ellis', '0324026', ['glide'], [
  ['city', 'Glide serves free meals every day, about 2,000 of them in 2019, and its Sunday service is known for its gospel choir. The Reverend Cecil Williams came in 1963 and opened the church to everyone the neighborhood had.', ['glide']],
  ['past', 'Lizzie Glide, a cattleman’s widow, bought the land and paid for the church. James W. Plachek designed it, and it opened in 1931.', ['glide']],
  ['design', 'Mission revival with a rose window and one tower. It joined the National Register in 2022.', ['glide']]]);
P('cadillachotel', 'Cadillac Hotel', '380 Eddy', '0333012', ['cadillac'], [
  ['past', 'Newman’s Gym was on the ground floor from 1924 to 1992. Jack Dempsey, Joe Louis and Muhammad Ali all trained here.', ['cadil']],
  ['city', 'Leroy and Kathy Looper’s group bought it in 1979 and turned it into the first successful low-income hotel renovation in the western United States. It houses about 160 people.', ['cadil', 'ut']],
  ['now', 'The Tenderloin Museum on the corner was flooded and has been closed since June 27, 2026. It is raising money to reopen.', ['tlmus']],
  ['design', 'Meyer & O’Brien, 1907, for visitors to the rebuilt city.', ['cadil', 'ut']]]);
P('hiberniab', 'Hibernia Bank', '1 Jones', '0349003', ['hibernia'], [
  ['design', 'Albert Pissis, 1892. San Franciscans called it the Paragon. When a newspaper asked 20 artists for the best building in the city, 14 chose this one.', ['hib']],
  ['past', 'The fire scorched it in 1906, and it was open again five weeks later.', ['hib']],
  ['past', 'The bank left in 1985. Police used it as a station through the 1990s, then it stood empty until a restoration finished in 2016. It now rents out for events.', ['hib']]]);
P('warfieldt', 'The Warfield', '982 Market', '0342018', ['warfield'], [
  ['past', 'It opened on May 13, 1922, as Loew’s vaudeville and movie palace. Bob Dylan played 14 nights here in 1979, and the Grateful Dead 15 in 1980.', ['warf']],
  ['now', 'The office half reopened on September 27, 2026, as Warfield Commons, home to 11 arts and news groups including KALW radio and the San Francisco Public Press.', ['warf2']],
  ['design', 'G. Albert Lansburgh, who also drew the Golden Gate Theatre a block away.', ['warf', 'ggt']]]);
P('ggtheatre', 'Golden Gate Theatre', '1 Taylor', '0343031', ['ggate'], [
  ['past', 'Lansburgh’s 2,300-seat vaudeville house opened in 1922. The Marx Brothers, Judy Garland, Louis Armstrong and Nat King Cole all played it.', ['ggt']],
  ['past', 'It was cut into two cinemas in the 1960s and shut in 1972. New owners restored it and opened in 1979 with A Chorus Line. It is a Broadway touring house today.', ['ggt']],
  ['design', 'The corner tower under its little dome closes the view where Taylor, Golden Gate and Market meet.', ['ggt', 'pim']]]);
P('gamhall', 'Great American Music Hall', '859 O’Farrell', '0717015', ['gamh'], [
  ['past', 'It opened in 1907 as Blanco’s, a restaurant and bordello backed by the political boss Christopher Buckley, who was blind. The gilded balcony and frescoed ceiling are from then.', ['gamh', 'ut']],
  ['past', 'The fan dancer Sally Rand ran it as the Music Box from 1936. It was nearly torn down before Tom Bradshaw bought it and renamed it in 1972.', ['gamh']],
  ['city', 'Seven hundred people fit. Jerry Garcia played here 30 times, and the Grateful Dead’s One from the Vault was recorded in the room.', ['gamh']]]);
P('hiltonsf', 'Hilton San Francisco Union Square', '333 O’Farrell', '0325031', ['hilton'], [
  ['money', 'With 1,921 rooms it is the largest hotel on the West Coast. It and Parc 55 next door sold together in November 2025 for $408 million, about 75 percent less than they were valued at in 2016.', ['hilt2', 'hilt']],
  ['design', 'William Tabler’s 1964 block was called a motel within a hotel: a ramp let guests park on the same floor as their room. The 46-story tower followed in 1971.', ['hilt']],
  ['screen', 'Barbra Streisand and Ryan O’Neal wreck a floor of it in What’s Up, Doc? (1972).', ['hilt', 'filmloc']]]);
P('curranth', 'Curran Theatre', '445 Geary', '0316018A', ['curran'], [
  ['now', 'The San Francisco Giants bought it in December 2025.', ['cur2']],
  ['past', 'It opened in 1922. The Phantom of the Opera ran here from 1993 to 1999, its longest run in the country outside New York.', ['cur', 'cur2']],
  ['screen', 'It is the theater in All About Eve (1950), standing in for New York.', ['cur']]]);
P('remb', 'Toni Rembe Theater', '415 Geary', '0316001A', ['rembe'], [
  ['past', 'Bliss & Faville’s Geary Theater opened in January 1910. The American Conservatory Theater has been here since 1967.', ['act']],
  ['past', 'The 1989 earthquake wrecked the auditorium, and the company worked in borrowed theaters for years while it was repaired.', ['act']],
  ['money', 'It was renamed in 2022 after a $35 million gift.', ['act']]]);
P('floodbldg', 'Flood Building', '870 Market', '0329005', [], [
  ['past', 'James L. Flood built it in 1904 on the site of the Baldwin Hotel, which burned in 1898. The frame came through 1906 and the inside was rebuilt.', ['floodb', 'ut', 'pim']],
  ['city', 'Long corridors, marble and wooden doors, with more than 225 small tenants. Dashiell Hammett worked here for the Pinkerton detective agency.', ['floodb']],
  ['design', 'Albert Pissis gave it a round prow facing the Powell Street cable car turntable.', ['pim']]]);

/* ---- Chinatown ---- */
P('oldstmarys', 'Old St. Mary’s', '660 California', '0241012', ['oldstm'], [
  ['past', 'The first Catholic cathedral in California, finished in 1854, with granite cut in China and brick shipped from New England around Cape Horn.', ['oldst']],
  ['past', 'The clock tower’s inscription, “Son, observe the time and fly from evil,” faced the brothels across the street. The 1906 fire burned out the inside. The walls stood, and it reopened in 1909.', ['oldst']],
  ['city', 'City landmark number 2. The Paulist fathers have run it since 1901.', ['oldst']]]);
P('singchong', 'Sing Chong Building', '601 Grant', '0242056', ['sing', 'china1903'], [
  ['past', 'After 1906 the city talked of moving Chinatown to the mudflats at Hunters Point. Merchants rebuilt faster than officials could plan, in a style meant to draw tourists, and the neighborhood stayed.', ['apchin', 'chcw']],
  ['design', 'This corner and the Sing Fat building across California Street, both from 1907 and 1908, set the look: a plain brick building with a pagoda on top. T. Paterson Ross and A. W. Burgren drew both for Chinese owners.', ['chmap', 'chcw']]]);
P('singfat', 'Sing Fat Building', '717 California', '0257001', [], [
  ['design', 'One of the pair of pagoda-topped bazaars at Grant and California by Ross & Burgren, finished in 1908. None of the ornament is strictly Chinese; it was an American idea of what China looked like, and it worked.', ['chmap', 'apchin']]]);
P('phonex', 'Chinese Telephone Exchange', '743 Washington', '0209009', ['cbank', 'phone1918', 'phonein'], [
  ['past', 'Callers here asked for people by name, because giving someone a number was thought rude. The operators were expected to know the subscribers and their addresses by heart, and to speak five Chinese dialects and English.', ['phone']],
  ['design', 'The three-tiered pagoda went up in 1909. Dial phones closed the exchange in 1949, and the Bank of Canton restored the building in 1960. It is still a bank.', ['phone']],
  ['past', 'Sam Brannan printed the California Star on this lot in 1846 and 1847. It was the city’s first newspaper.', ['phone2']]]);
P('portsq', 'Portsmouth Square', 'Kearny and Washington', '0209017', ['ports', 'ports1850'], [
  ['past', 'San Francisco started here. This was the plaza of the Mexican village of Yerba Buena, and on July 9, 1846, the crew of the USS Portsmouth raised the American flag on it. In 1848 Sam Brannan showed the town its first California gold.', ['psq']],
  ['now', 'It closed on June 10, 2026, for a full rebuild and is due back in the middle of 2028. The footbridge over Kearny came down in August, and large cranes arrived in December.', ['psq2', 'psq3']],
  ['city', 'People call it Chinatown’s living room. Most homes nearby are single rooms, so card games, tai chi and children’s birthdays happen here.', ['psq', 'psq2']],
  ['design', 'The garage underneath was dug in the early 1960s, which is why the park sits up on a deck.', ['psq']]]);
P('huntpark', 'Huntington Park', 'California and Taylor', '0245002', [], [
  ['past', 'A railroad mansion stood here first. David Colton, the Central Pacific’s lawyer, built a white wooden palace on the corner in 1872, to designs by S. C. Bugbee and Son. Collis Huntington, one of the railroad’s Big Four, bought it in 1892 for $250,000.', ['huntpk2', 'huntpk3']],
  ['past', 'The earthquake and fire of April 1906 destroyed the house, and people who had lost their homes camped on the empty lot. Huntington’s widow, Arabella, gave the land to the city in 1915 as a park.', ['huntpk', 'huntpk2']],
  ['design', 'The fountain in the middle is a copy of the Fontana delle Tartarughe, the turtle fountain of 1580s Rome. William and Ethel Crocker bought it for their Hillsborough estate in the early 1900s, and their four children gave it to the city in 1954.', ['huntpk', 'huntpk2', 'huntpk4']],
  ['now', 'The park covers 1.3 acres and is open from 5 am to midnight, with lawns, benches and a small playground. The city’s 2025 park ratings gave it 98 points out of 100.', ['huntpk', 'huntpk4']],
  ['city', 'In the late 1970s the Nob Hill Association and the city’s park department began restoring it together. Grace Cathedral, the Flood Mansion and the Huntington Hotel all face it.', ['huntpk2']]]);
P('tinhow', 'Tin How Temple', '125 Waverly', '0210034', ['waverly'], [
  ['past', 'One of the oldest Chinese temples in the country, founded around 1852 to Mazu, goddess of the sea, by people who had just crossed it. The 1906 fire burned the building, but the goddess, the bell and part of the altar were saved.', ['tinh']],
  ['design', 'The Sue Hing Benevolent Association rebuilt here in 1911 and put the temple on the top floor. It closed in 1955 and reopened on May 4, 1975.', ['tinh']],
  ['city', 'Visitors are welcome and it is free. Photography is not allowed.', ['tinh']]]);
P('sixco', 'Chinese Six Companies', '843 Stockton', '0224002', [], [
  ['past', 'The Chinese Consolidated Benevolent Association joined the district associations that met new arrivals, settled quarrels, sent the dead home for burial and hired lawyers against the exclusion laws. For decades it was close to a government for Chinatown.', ['chcw', 'chmap']],
  ['design', 'Built in 1908, with curved tile eaves over a colored facade on Stockton Street.', ['chmap', 'roll']]]);
P('cameron', 'Cameron House', '920 Sacramento', '0224008', ['camkids'], [
  ['past', 'From 1874 this Presbyterian mission sheltered Chinese girls and women sold into servitude or prostitution. Donaldina Cameron ran it from 1899 and led raids to get people out; more than 2,000 passed through.', ['cam', 'camw']],
  ['past', 'Tien Fuh Wu came as a rescued child and became Cameron’s interpreter and partner for decades. In 2026 the block of Joice Street beside the house was given her name too.', ['cam2']],
  ['design', 'Julia Morgan rebuilt it in clinker brick in 1908, after the first house was dynamited to slow the fire. It is landmark 44 and still a family service center.', ['cam']]]);
P('chinhosp', 'Chinese Hospital', '845 Jackson', '0192041', [], [
  ['past', 'Other hospitals turned Chinese patients away, so the community opened its own dispensary in 1899 and, with 15 organizations raising the money, a full hospital in 1925.', ['chosp']],
  ['past', 'Bruce Lee was born here on November 27, 1940, while his father toured with the Cantonese opera.', ['chosp']],
  ['design', 'The seven-story hospital you see opened in 2016 where the 1925 building stood.', ['chosp']]]);
P('chsa', 'Chinese Historical Society of America', '965 Clay', '0224079', ['chsa'], [
  ['design', 'Julia Morgan built this for the Chinatown YWCA in 1932, with green tile roofs, a courtyard and a dragon in the floor. It is landmark 122.', ['chsaw', 'lm']],
  ['city', 'The society was founded in 1963 and has had its museum here since November 2001.', ['chsaw']]]);
P('ihotel', 'International Hotel', '848 Kearny', '0195019', ['ihotel'], [
  ['past', 'About 3,000 people surrounded the old I-Hotel on the night of August 3, 1977, to protect it. Some 400 riot police broke through before dawn and put out the last 55 tenants, most of them elderly Filipino and Chinese men. The building came down and the lot sat empty for more than 20 years.', ['ihot']],
  ['past', 'It was the last piece of Manilatown, once ten blocks along Kearny Street. The hungry i nightclub began in its basement.', ['ihot']],
  ['city', 'The replacement opened in 2005 with apartments for low-income elders, St. Mary’s School and the Manilatown Center.', ['ihot']]]);
P('fortune', 'Golden Gate Fortune Cookies', '56 Ross Alley', [77.5, 668], [], [
  ['city', 'Women fold cookies by hand off a turning griddle, thousands a day. The factory has been in this alley since 1962 and joined the city’s Legacy Business Registry in 2016.', ['ggfc']],
]);
P('hiltonfd', 'Hilton Financial District', '750 Kearny', '0208024', [], [
  ['past', 'The old Hall of Justice stood here until the late 1960s, when it was cleared for a Holiday Inn.', ['roll', 'psq']],
  ['now', 'The footbridge that joined it to Portsmouth Square was taken down in August 2026.', ['psq2']],
  ['screen', 'The sniper in Dirty Harry (1971) picks off a swimmer in its rooftop pool from the top of 555 California.', ['c555b']]]);

/* ---- Financial District ---- */
P('pyramid', 'Transamerica Pyramid', '600 Montgomery', '0207032', ['pyramid'], [
  ['design', 'William Pereira tapered it to let more light reach the street. It is 853 feet tall, 48 floors of offices with a 212-foot spire on top, and the two ears hold an elevator and a stair.', ['tapw']],
  ['past', 'The Montgomery Block stood here from 1853, with offices and rooms for the city’s bankers, lawyers and artists. It outlived the 1906 fire and was torn down for a parking lot in 1959.', ['tapw']],
  ['money', 'Yoda PLC of Cyprus bought it in spring 2026 for a reported $691 million. Tiger Global then signed for its top floor at a record $300 a square foot.', ['tap', 'tap2']],
  ['now', 'The center leased more than 126,000 square feet in the first nine months of 2026.', ['tap26']],
  ['city', 'The redwood grove beside it, brought from the Santa Cruz Mountains, is open to the public.', ['tapw']],
  ['screen', 'It looms over Invasion of the Body Snatchers (1978).', ['filmloc']]]);
P('c555', '555 California Street', '555 California', '0259026', ['c555p', 'heart'], [
  ['design', 'Wurster, Bernardi & Emmons with Skidmore, Owings & Merrill, and Pietro Belluschi advising, 1969. Thousands of bay windows in dark red granite pick up the shape of the city’s houses. At 779 feet it was the tallest building in the West until the Pyramid passed it in 1972.', ['c555b']],
  ['city', 'Masayuki Nagare’s 200-ton block of black granite in the plaza is called Transcendence. Everyone calls it the Banker’s Heart.', ['c555b']],
  ['past', 'It was the world headquarters of Bank of America until a 1998 merger moved the bank to Charlotte.', ['c555b']],
  ['money', 'Vornado owns 70 percent and the Trump Organization 30. Leases signed in 2026 reached a record $163 a square foot for the building. It is assessed at $1.43 billion.', ['c555', 'c555b', 'roll']],
  ['screen', 'It is the burning skyscraper’s exterior and plaza in The Towering Inferno (1974), and the sniper in Dirty Harry (1971) shoots from its roof.', ['c555b', 'filmloc']]]);
P('c345', '345 California Center', '345 California', '0261017', [], [
  ['design', 'Skidmore, Owings & Merrill, 1986. Two towers at the top turn 45 degrees to the street and join by glass bridges; people compare them to tweezers. At 695 feet it fills the middle of its block and leaves the older banks on the corners.', ['c345']],
  ['city', 'The top 11 floors are the Four Seasons at Embarcadero, where a bathtub can come with a view of both bridges.', ['c345']]]);
P('c101', '101 California', '101 California', '0263011', ['c101p'], [
  ['design', 'Philip Johnson and John Burgee, 1982: a faceted glass silo with its base cut away on a slant to make a lobby like a greenhouse, on a sunny triangle of plaza.', ['c101']],
  ['past', 'On July 1, 1993, a gunman killed eight people and wounded six in a law office on the 34th floor. It pushed Congress toward the 1994 ban on assault weapons. There is a memorial garden in the plaza.', ['c101']],
  ['now', 'Sidley Austin moved into 52,755 square feet here in February 2026.', ['c101s']],
  ['money', 'Assessed at $1.12 billion, third on this map after Salesforce Tower and 555 California.', ['roll']]]);
P('mexch', 'Merchants Exchange', '465 California', '0260015', ['mexch'], [
  ['past', 'Merchants came here to hear which ships had been sighted, and what they carried, so they could get to the dock first. This is the third Exchange building, from 1904, and one of the few towers to survive 1906.', ['mexch']],
  ['design', 'Daniel Burnham and Willis Polk outside. Julia Morgan designed the lobby and the great hall, where William Coulter’s five ship murals hang, each 16 feet by 18. A ballroom upstairs has her name.', ['mexch']],
  ['money', 'The owner, Clint Reilly, refinanced it for $50 million.', ['mexch2']]]);
P('bankcal', 'Bank of California', '400 California', '0239003', ['bofcal'], [
  ['design', 'Bliss & Faville’s 1908 temple is a single great banking hall. In 1967 a ridged concrete tower of 22 floors was put up beside it.', ['bcal']],
  ['past', 'William Ralston’s bank opened in 1864 and grew with the Comstock silver mines. This was the first commercial building finished in the district after 1906.', ['bcal']]]);
P('millsb', 'Mills Building', '220 Montgomery', '0268007', ['mills'], [
  ['design', 'Burnham & Root of Chicago, 1892. It is counted as the city’s second skyscraper, after the Chronicle Building of 1890, with round Romanesque arches at the street.', ['millsw']],
  ['past', 'The banker Darius Ogden Mills paid for it. Willis Polk restored it after 1906 and extended it twice. The 22-story Mills Tower on Bush opened in 1932.', ['millsw']]]);
P('pacexch', 'Pacific Exchange', '301 Pine', '0268001', ['pacex'], [
  ['design', 'Milton Dyer designed it in 1915, and it was turned into a stock exchange by Miller & Pflueger in 1930. Ralph Stackpole carved the two giant granite groups out front.', ['pacx']],
  ['design', 'The tower next door at 155 Sansome holds Diego Rivera’s first mural in the United States, The Allegory of California (1931), in a private club’s stairwell.', ['pacx', 'pim']],
  ['city', 'Trading moved to computers and the floor closed in 2002. It is an Equinox gym now.', ['pacx']]]);
P('oldfed', 'Old Federal Reserve Bank', '400 Sansome', '0229003', ['fedres'], [
  ['design', 'George Kelham, 1924: a temple front with a stepped, more modern block above. Jules Guerin, who chose the colors of the 1915 world’s fair, painted the lobby mural.', ['fedr']],
  ['past', 'The Fed moved to Market Street in 1983. The law firm Orrick was here until 2002. As the Bently Reserve it now rents out the banking hall for events and offices upstairs.', ['fedr']]]);
P('embarc', 'Embarcadero Center', '1 Embarcadero Center', '0230028', ['embar'], [
  ['design', 'John Portman’s thin slab towers, built between 1968 and 1981, are joined by three levels of shops and footbridges. Five of them stand in a row from Battery Street to the water.', ['embw']],
  ['past', 'It was called Rockefeller Center West after its lead investor. The city’s wholesale produce market was cleared to make room, along with the homes of about 200 single men and two dozen families.', ['embw']],
  ['past', 'In 1967 people fought over its height, because two towers went far past the 25-story limit.', ['embw']],
  ['money', 'BXP, which also owns Salesforce Tower, bought it in 1998 for $1.233 billion.', ['embw']],
  ['city', 'The cinema closed in 2022. City planners decided in 2023 that the complex is old and important enough to count as historic.', ['embw']]]);
P('hyattreg', 'Hyatt Regency', '5 Embarcadero Center', '0234017', [], [
  ['design', 'Portman again, 1973. The rooms lean out over an atrium 170 feet high with Charles Perry’s Eclipse, a 40-foot sphere of gold aluminum tubes, in the middle of it.', ['hyr']],
  ['money', 'Blackstone funds bought it in summer 2026 for $279 million, and put it back on the market within weeks.', ['hyr', 'hyr2', 'hyr3']],
  ['screen', 'The atrium is in The Towering Inferno (1974) and Mel Brooks’s High Anxiety (1977).', ['hyr']]]);
P('baybr', 'Bay Bridge', 'Interstate 80 to Yerba Buena Island and Oakland', [1861, 137], ['baybr'], [
  ['past', 'It opened at 12:30 pm on November 12, 1936, six months before the Golden Gate Bridge, and cost $53.6 million, about $6 million less than planned. Charles H. Purcell was the chief engineer.', ['bbfhwa', 'bbwiki']],
  ['design', 'The side you see from the city is two suspension bridges end to end, sharing one concrete anchorage in the middle of the bay. Each has a main span of 704 meters (2,310 feet). The four steel towers stand about 160 meters tall.', ['bbst', 'bbab']],
  ['past', 'Cars once ran both ways on the upper deck, with trucks, buses and commuter trains below. Today the upper deck is westbound, into the city, and the lower deck eastbound.', ['bbwiki']],
  ['money', 'Driving into the city costs $9.00 since January 1, 2027, collected in Oakland. It carries about 260,000 vehicles a day, more than a third of the traffic on the state’s toll bridges here.', ['bbtoll', 'bbmtc', 'bbwiki']],
  ['past', 'The 1989 Loma Prieta earthquake dropped a piece of the eastern span’s upper deck. A new eastern span opened in September 2013 for $6.4 billion; the western side is the original steel.', ['bbmtc', 'bbwiki', 'bbab']],
  ['now', 'The Bay Lights, Leo Villareal’s moving light sculpture on the cables, came back on March 20, 2026 after three dark years: 48,000 new LEDs, paid for with $11 million in private gifts. Switch the page to night to see them.', ['bblights', 'bblights2']]]);
P('ferryb', 'Ferry Building', '1 Ferry Building', '9900275', ['ferry', 'ferry1908'], [
  ['past', 'A. Page Brown’s building opened on July 13, 1898. Before the bridges it was the second busiest transit terminal in the world, after Charing Cross in London.', ['fer']],
  ['past', 'It came through 1906. From the late 1950s the Embarcadero Freeway cut it off from the city, until the 1989 earthquake brought the freeway down.', ['fer']],
  ['design', 'The 245-foot tower may follow the Giralda in Seville. The long skylit nave upstairs was opened up again in the 2003 restoration that made it a food hall.', ['fer']],
  ['now', 'Lucania opened in 2026 in a corner that had been empty for years. An engineering report for the Port says that in an extreme earthquake the building could partly collapse.', ['fer2', 'fer3']],
  ['now', 'Work began on December 14, 2026, on a $40 million park across the road, where Embarcadero Plaza and the Vaillancourt Fountain are.', ['emp']]]);
P('maritimep', 'One Maritime Plaza', '300 Clay', '0204021', ['maritime'], [
  ['design', 'Edward Bassett of Skidmore, Owings & Merrill put the earthquake bracing on the outside in 1967, in giant steel X’s. Alcoa’s bosses wanted a normal glass wall until he flew to Pittsburgh with a model.', ['mar']],
  ['design', 'The horizontal bars were added in 2003, in a retrofit meant to survive a repeat of 1906. Plenty of architects still miss the clean X’s.', ['mar']],
  ['now', 'Ropes & Gray moved its San Francisco office here in 2026. Google leased about a third of the tower in 2018.', ['mar', 'mar2']]]);
P('sentinelb', 'Sentinel Building', '916 Kearny', '0176013', ['sentinel'], [
  ['design', 'The copper-green flatiron at Columbus and Kearny, by Salfield & Kohlberg. Its frame was going up when the 1906 earthquake hit, and it was finished in 1907.', ['sent']],
  ['past', 'Abe Ruef, the boss who ran City Hall, kept the top floor until he went to San Quentin for bribery. In the 1950s the hungry i was in the basement, and the Kingston Trio later owned the building.', ['sent']],
  ['screen', 'Francis Ford Coppola bought it in the early 1970s, and his studio, American Zoetrope, has been upstairs ever since.', ['sent']],
  ['money', 'Coppola pledged it as security for a loan in November 2025.', ['sent2']]]);
P('hotalingb', 'Hotaling Building', '451 Jackson', '0196019', ['hotaling'], [
  ['past', 'The fire of 1906 stopped short of A. P. Hotaling’s whiskey warehouse, saved by a mile of hose from the bay. It gave the city a rhyme: “If, as they say, God spanked the town for being over-frisky, why did He burn His churches down and spare Hotaling’s whiskey?”', ['hotal']],
  ['design', 'Built in 1866 with cast iron columns and iron fire shutters. It is landmark 12, in Jackson Square, the largest group of Gold Rush commercial buildings left in the city.', ['hotal', 'lm']]]);
P('fugazi', 'Old Transamerica Building', '4 Columbus', '0195002', [], [
  ['design', 'A white terra-cotta wedge built after the fire for John Fugazi’s bank.', ['fugz']],
  ['past', 'Transamerica had its headquarters here before it built the Pyramid across the street, so the company moved about 200 feet.', ['fugz', 'tapw']]]);
P('palaceh', 'Palace Hotel', '2 New Montgomery', '3707052', ['palcourt', 'palace', 'palfire'], [
  ['past', 'William Ralston’s Palace of 1875 was the largest hotel in the West and, for more than ten years, the tallest building in the city. It burned on April 18, 1906.', ['pal']],
  ['past', 'The hotel you see opened on December 19, 1909. President Warren Harding died in its presidential suite in August 1923.', ['pal']],
  ['design', 'The Garden Court, under a dome of leaded glass, stands where carriages pulled into the first hotel’s courtyard. Maxfield Parrish painted The Pied Piper for the bar.', ['pal']]]);
P('c650', '650 California', '636 California', '0241025', [], [
  ['design', 'Edward Bassett of Skidmore, Owings & Merrill drew it for Hartford Insurance. Finished in 1964 at 466 feet, it ended the Russ Building’s 37 years as the city’s tallest and set off the arguments about towers beside Chinatown.', ['c650', 'russ']],
  ['money', 'Assessed at $371 million.', ['roll']]]);
P('c50', '50 California', '50 California', '0235022', [], [
  ['design', 'Welton Becket, 1972: 37 floors and 487 feet of plain, pale frame.', ['c50']]]);

/* extra facts for places already on the walk */
{ const s = PLACES.find(p => p.id === 'sft'); s.ph.push('sft18'); s.f.push(
  ['past', 'Three teams bid for the site in 2007. Hines and César Pelli beat Richard Rogers and Skidmore, Owings & Merrill with a tower first drawn at 1,200 feet. The land sold for $192 million and work began on March 27, 2013.', ['sft']],
  ['past', 'It was the Transbay Tower until April 2014, when Salesforce signed for 714,000 square feet, a lease worth $560 million over 15 and a half years. The first people moved in on January 8, 2018. The next year it was named best tall building in the world.', ['sft']],
  ['now', 'Accenture renewed 51,000 square feet in December 2026. The AI company Zyphra took over the 44th floor in March.', ['sftacc', 'sftzy']]); }

Object.assign(TOWERS, {
  'Hilton Union Square': ['1971', 'The 46-story tower of the Hilton, sold in November 2025 with Parc 55 next door.', ['hilt', 'hilt2'], 'hilton'],
  'One Embarcadero Center': ['1970', 'The first of John Portman’s slabs.', ['embw'], 'embar'], 'Four Embarcadero Center': ['1981', 'The last and tallest of the row.', ['embw'], 'embar'],
  '50 California': ['1972', 'Welton Becket’s pale frame.', ['c50']], '650 California': ['1964', 'It took the title of tallest from the Russ Building.', ['c650']], 'One Post': ['1969', 'The McKesson tower, on the Market Street corner at Post.', ['osm', 'roll']],
  'Post Montgomery Tower': ['1982', 'Office tower above the banking hall at Post and Montgomery.', ['osm', 'roll']], '333 Bush': ['1986', 'A 43-story tower with homes on top.', ['osm', 'roll']], 'One California': ['1969', 'The tower at the foot of California Street, by Market.', ['osm', 'roll']],
  'One Rincon Hill': ['2008', 'The 60-story apartment tower beside the Bay Bridge ramps.', ['osm', 'roll']], '706 Mission': ['2020', 'Four Seasons Private Residences, homes above the Mexican Museum’s space.', ['osm', 'roll']], 'Fairmont Tower': ['1962', 'The Fairmont’s 22-story addition.', ['fairm', 'roll'], 'fairmont'] });
}
const TOWERX = [['Hilton Union Square', -348, -457, 148], ['One Embarcadero Center', 647, 554, 173], ['Four Embarcadero Center', 936, 641, 174], ['50 California', 852, 509, 159], ['650 California', 157, 374, 143], ['One Post', 380, -80, 161], ['Post Montgomery Tower', 324, -32, 153], ['333 Bush', 345, 123, 151], ['One California', 862, 414, 140], ['One Rincon Hill', 1302, -412, 195], ['706 Mission', 366, -379, 160], ['Fairmont Tower', -196, 366, 108]];
// Neighborhood pages: name, center, a line, paragraphs with sources, photos, places to start with
const HOODP = {
  'Nob Hill': { ph: ['nobview', 'markold'], t: [['Cable cars made it. Before 1878 the hill was too steep for horses; afterward the railroad founders and silver kings put their palaces on top, and the fire of 1906 took all but one of them.', ['nobw', 'floodm']], ['Hotels, clubs and a cathedral took over the mansion sites. South of Pine Street, one generation of builders filled the slope with apartment houses and residential hotels, now a National Register district of 296 buildings.', ['nobw', 'lnh']]], go: ['gracec', 'floodman', 'fairmont', 'markh', 'huntington', 'cablebarn', 'masonicaud', 'bohemian'] },
  Tenderloin: { ph: ['tender', 'cadillac'], t: [['Theaters, nightclubs and hundreds of small hotels went up here in the 20 years after 1906. The Uptown Tenderloin Historic District counts more than 400 contributing buildings, one of the biggest sets of residential hotels in the country.', ['ut', 'tlw']], ['Those cheap rooms are why it stayed poor, and also why it stayed. Housing nonprofits bought many of the hotels from the 1970s on, which has kept families, elders and new immigrants within walking distance of Union Square.', ['tlw', 'cadil']]], go: ['comptons', 'glidech', 'cadillachotel', 'gamhall', 'hiberniab', 'warfieldt', 'ggtheatre', 'hiltonsf', 'curranth', 'remb'] },
  Chinatown: { ph: ['chinawash', 'china1903'], t: [['The oldest Chinatown in North America, settled around 1848 at Portsmouth Square. Exclusion laws and housing covenants kept people inside a few blocks for almost a century, so everything the community needed was built here: temples, schools, a hospital, a telephone exchange.', ['chcw', 'phone', 'chosp']], ['Nearly every building dates from the years right after 1906. A new public health center is under construction on Mason Street, a $76 million rebuild that began in July 2026.', ['chcw', 'cphc']]], go: ['portsq', 'singchong', 'oldstmarys', 'phonex', 'tinhow', 'cameron', 'chinhosp', 'chsa', 'ihotel', 'sixco', 'fortune', 'dragongate'] },
  'Financial District': { ph: ['fidi', 'pyramid'], t: [['Most of it is landfill. Montgomery Street was the waterfront in 1848, and ships abandoned in the Gold Rush are still under the streets toward the bay.', ['fidiw', 'shore']], ['Banks came for the silver, then burned and rebuilt in stone. Towers followed in a rush between 1964 and 1986, until voters capped how much could be built each year. The pandemic emptied it; in 2026 it is filling again.', ['fidiw', 'cw']]], go: ['pyramid', 'c555', 'c101', 'c345', 'mexch', 'ferryb', 'baybr', 'embarc', 'sentinelb', 'hotalingb', 'pacexch', 'oldfed', 'hunter', 'hallidie'] },
  'Union Square': { ph: ['fromPow'], t: [['The city’s shopping and theater district since the 1870s, named for rallies in support of the Union before the Civil War.', ['usq']]], go: ['s450', 'beacon', 'curranth', 'floodbldg', 'hiltonsf', 'garage', 'whitehouse'] },
  'South of Market': { ph: ['sft18', 'terminal'], t: [['Factories, rooming houses and warehouses until the 1980s. The towers around the transit center are nearly all from this century, on land freed when the Embarcadero Freeway and the old terminal came down.', ['tc', 'fidiw']]], go: ['sft', 'transit', 'palaceh', 'foundry', 'first100', 'marwedel'] }
};

"""Topics kept as news subjects. Sorted by hand from the alphabetical list of names, printed without saying whether a name entered or left.

Kept: events, people and organisations in the news, issues, and cities or regions that stand for an event. Left out: countries and nationalities, whole
continents, bloggers, bylines, blog names, column titles and words that are not a subject. Names on one line are one subject.
"""
GROUPS = [g.split(" ; ") for g in """AIDS
Alaa
Alan Johnston
Algeria Protests
Ai Xiaoming
Guo Jing
America's Cup ; Team New Zealand
Australian Prime Minister John Howard ; John Howard ; Howard
Bahrain Protests
Bali
Balochistan
Barack Obama ; United States President Barack Obama
Baseball World Cup
Beijing Olympics ; Olympics ; Olympic ; Paris Olympic Games
British Prime Minister Tony Blair
CLICO
COVID-19
Cameroon Elections
Carifesta
Charlie Hebdo
Chernobyl
Chinese New Year
Christchurch
Christmas
Commonwealth Games
Copenhagen
Crimea
Dilma Rousseff
Egypt Protests ; Egypt Revolution ; Tahrir Square
Hosni Mubarak ; Mubarak
Eurovision Song Contest ; Eurovision
FIFA World Cup ; Fifa World Cup ; World Cup ; FIFA
Ferguson
Fidel
Fred Thompson
G8 Summit
Gabon Unrest
Gaddafi
Gaza Strip ; Gaza
George Bush
Gippsland Football League ; Traralgon
Gori
South Ossetia
Green Party of Ontario ; Ontario Votes
Gulf of Mexico
Haiyan ; Yolanda
India Elections ; Indian Elections
Ivoire Unrest
Khamenei
Kony
Macedonia Protests
Madonna
Mir Hussein Mousavi
Muslim Brotherhood
Nagorno Karabakh ; Nagorno-Karabakh
Nicolas Sarkozy ; Sarkozy
Nigeria Elections
Oaxaca
Oleg Kashin
Port-au-Prince
Pussy Riot
Vladimir Putin ; Putin
Ramadan
Rugby World Cup
Shahbag
South Sudan Referendum
Space Shuttle Atlantis ; Atlantis
Special Coverage Pakistan Votes
Special Coverage Ukraine
Taipei Game Show
Thaksin Shinawatra ; Thaksin
Tiananmen Massacre
Tibet
Tobago Carnival
Tour de Taiwan
Tunisia Revolution
United States Presidential
Usain Bolt
Uyghur
Vybz Kartel
Western Sahara
Wikileaks
Wuhan
Xiamen
Yunus""".split("\n")]
GROUP = {n: i for i, g in enumerate(GROUPS) for n in g}

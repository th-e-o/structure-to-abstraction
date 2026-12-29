"""The 64 relations. Written by hand so that press coverage could defend either direction."""
PAIRS = """tariffs > US inflation
tariffs > the dollar
tariffs > US manufacturing jobs
tariffs > Chinese exports
AI investment > productivity
AI investment > electricity demand
AI investment > tech valuations
AI investment > the unemployment rate
AI investment > corporate debt
electricity demand > utility stocks
electricity demand > gas prices
oil prices > US inflation
oil prices > airline profits
oil prices > shale drilling
oil prices > the Canadian dollar
Gulf tensions > oil prices
Gulf tensions > shipping costs
Gulf tensions > gold
shipping costs > food prices
shipping costs > euro area inflation
the dollar > emerging market debt
the dollar > gold
the dollar > US exports
the dollar > copper prices
US inflation > Treasury yields
US inflation > consumer confidence
US inflation > wage growth
Fed policy > Treasury yields
Fed policy > bank lending
Fed policy > house prices
Fed policy > the dollar
Fed policy > small-cap stocks
Treasury yields > house prices
Treasury yields > bank profits
Treasury yields > tech valuations
Treasury yields > the yen
the US deficit > Treasury yields
the US deficit > US growth
the US deficit > the term premium
German defence spending > Bund yields
German defence spending > euro area growth
German defence spending > steel demand
German defence spending > French bond spreads
ECB policy > the euro
ECB policy > Italian bond spreads
ECB policy > Spanish property
Bank of Japan policy > the yen
Bank of Japan policy > Japanese bank stocks
the yen > carry trades
the yen > Japanese exports
carry trades > market volatility
Chinese stimulus > copper prices
Chinese stimulus > the yuan
Chinese stimulus > luxury sales
Chinese exports > euro area inflation
Chinese exports > German car makers
immigration > wage growth
immigration > US growth
private credit > bank profits
private credit > default rates
stablecoins > Treasury demand
stablecoins > bank deposits
gas prices > German industry
gas prices > fertiliser costs"""
PAIRS = [tuple(l.split(" > ")) for l in PAIRS.split("\n")]
assert len(set(PAIRS)) == 64
if __name__ == "__main__":
    print(len({x for p in PAIRS for x in p}), "entities")

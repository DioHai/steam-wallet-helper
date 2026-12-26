import statistics, math

def volatility(series,today):
 changes=[math.log(series[i]/series[i-1]) for i in range(today-30,today) if i in series and i-1 in series]
 return round(100*statistics.pstdev(changes),2) if len(changes)>=20 else None

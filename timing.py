"""Same-day market snapshots. A seven-day holding return is a separate measure."""
from datetime import date, timedelta
from statistics import median

EPOCH = date(1970, 1, 1)
WINDOWS = (7, 30, 90)

def summarize(buy, steam, today, net):
    """Closed Beijing calendar days only. Prices in fen, ratios in percent."""
    pairs = []
    for day in range(today - 90, today):
        if day not in buy or day not in steam:
            continue
        cost = round(buy[day] * 100)
        received = net(steam[day])
        if cost > 0 and received > 0:
            pairs.append((day, cost, round(steam[day]*100), cost*100/received))
    result = []
    for days in WINDOWS:
        sample = [p for p in pairs if p[0] >= today-days]
        row = dict(days=days, count=len(sample))
        result.append(row)
        if not sample:
            continue
        prices = sorted(p[1] for p in sample)
        ratios = sorted(p[3] for p in sample)
        best = min(sample, key=lambda p:(p[3],-p[0]))
        q = (len(sample)-1)//4
        row.update(
            low=prices[0], mid=int(median(prices)), qPrice=prices[q],
            steam=int(median(p[2] for p in sample)),
            midRatio=round(median(ratios),2), qRatio=round(ratios[q],2),
            bestDate=str(EPOCH+timedelta(days=best[0])),
            bestCost=best[1], bestSteam=best[2], bestRatio=round(best[3],2),
            lag=today-sample[-1][0])
    return result

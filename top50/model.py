"""Offline annual research only. All money in integer minor units."""

# XLG USD total returns, basis points. https://totalrealreturns.com/n/XLG
HISTORY = dict(enumerate([1138,422,1127,2304,-359,3204,2415,3077,-2429,3816,3349,1951],2014))


def agent(history):
    """Walk-forward 3-nearest-neighbour classifier. Abstain with little data."""
    if len(history) < 6:
        return 0
    neighbours = sorted(zip(history[:-1],history[1:]),key=lambda x:abs(x[0]-history[-1]))[:3]
    return 5000 if sum(y < 0 for _,y in neighbours) >= 2 else 10000


def plan(capital, rate, costs, fraction):
    if any(type(x) is not int for x in (capital,rate,costs,fraction)):
        raise ValueError('integer inputs required')
    if not (0 < capital and 0 <= costs < capital and 0 <= rate <= 10000 and 0 <= fraction <= 10000):
        raise ValueError('invalid plan')
    # Minimum reserve, rounded up. Unused risk budget remains in reserve.
    minimum = (capital*10000 + 9999 + rate)//(10000+rate)
    budget = capital-costs-minimum
    if budget < 0:
        raise ValueError('floor infeasible after costs')
    equity = budget*fraction//10000
    return capital-costs-equity, equity


def settle(positions, actual_rate, equity_return):
    reserve,equity = positions
    return reserve*(10000+actual_rate)//10000 + equity*(10000+equity_return)//10000


def replay():
    prior = []
    for year,r in HISTORY.items():
        if len(prior)>=6:
            exposure = agent(prior)
            def scenario(f):
                p = plan(1000000,400,1000,f)
                return (settle(p,400,r)-1000000)/10000
            yield year,r/100,exposure/100,scenario(exposure),scenario(10000),scenario(0)
        prior.append(r)


if __name__=='__main__':
    print('Year XLG% BudgetUsed% Agent% FullBudget% ReserveOnly%')
    for row in replay():
        print('%d %.2f %.0f %.4f %.4f %.4f'%row)

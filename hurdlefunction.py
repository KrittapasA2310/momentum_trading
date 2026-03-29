def run_diy_backtest(expected_df, actual_rets_df, gamma=1.0, cost_per_trade=0.0005):
    results = []
    prev_p = pd.Series(0, index=expected_df.columns) # Current positions: 1, 0, or -1

    for i in range(len(expected_df)):
        date = expected_df.index[i]
        e_row = expected_df.iloc[i].dropna()
        if len(e_row) < 10:
            results.append({'Date': date, 'Gross': 0, 'Net': 0, 'Turnover': 0})
            continue

        # 1. Normalization
        w0 = 0.5 * e_row.abs().sum()
        en = e_row / w0

        # 2. Set Hurdle
        h = gamma * en.std()

        # 3. Build x and y arrays for ranking
        p_prev_row = prev_p.reindex(en.index, fill_value=0)

        # x logic for Longs4
        x = en.copy()
        x.loc[p_prev_row == 0] -= h
        x.loc[p_prev_row == -1] -= 2*h

        # y logic for Shorts
        y = -en.copy()
        y.loc[p_prev_row == 0] -= h
        y.loc[p_prev_row == 1] -= 2*h

        # 4. Select Positions (Top p*N)
        k = int(round(0.2 * len(en)))
        curr_longs = x.nlargest(k).index
        curr_shorts = y.nlargest(k).index

        # Update position vector
        curr_p = pd.Series(0, index=en.index)
        curr_p.loc[curr_longs] = 1
        curr_p.loc[curr_shorts] = -1

        # 5. Calculate Returns and Turnover
        gross_ret = (actual_rets_df.loc[date, curr_longs].mean() -
                     actual_rets_df.loc[date, curr_shorts].mean())

        # Calculate changes in positions
        diff = curr_p.reindex(prev_p.index, fill_value=0) - prev_p
        turnover = diff.abs().sum() / (1 * k)

        net_ret = gross_ret - (turnover * cost_per_trade)

        results.append({'Date': date, 'Gross': gross_ret, 'Net': net_ret, 'Turnover': turnover})
        prev_p = curr_p

    return pd.DataFrame(results).set_index('Date')

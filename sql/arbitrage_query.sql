WITH pairs AS (
  SELECT a.arrival_date, a.commodity,
         a.market AS market_from, b.market AS market_to,
         a.modal_price AS buy_price, b.modal_price AS sell_price,
         d.distance_km
  FROM clean_prices a
  JOIN clean_prices b ON a.arrival_date = b.arrival_date AND a.commodity = b.commodity
  JOIN market_distances d ON a.market = d.market_from AND b.market = d.market_to
  WHERE a.modal_price < b.modal_price AND d.distance_km >= 50
),
profit_calc AS (
  SELECT *,
    (sell_price - buy_price) AS price_gap,
    (distance_km * 2.0) AS transport_cost,
    (buy_price * 0.05) AS spoilage_cost,
    (sell_price - buy_price) - (distance_km * 2.0) - (buy_price * 0.05) - 50 AS real_profit
  FROM pairs
)
SELECT *,
  COUNT(*) OVER (PARTITION BY market_from, market_to) AS profitable_days,
  RANK() OVER (PARTITION BY market_from, market_to ORDER BY real_profit DESC) AS profit_rank
FROM profit_calc
WHERE real_profit >= 100
ORDER BY real_profit DESC;
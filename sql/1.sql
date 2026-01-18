WITH delist_pairs AS (
    /* ============================
       Binance 现货下架 2025-12-05
       ============================ */
    SELECT 'binance' AS exchange, 'spot' AS type, 'ACH-BTC'      AS pair, '2025-12-05' AS delist_date UNION ALL
    SELECT 'binance',              'spot',               'DENT-ETH',                   DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'EGLD-FDUSD',                 DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'HAEDAL-BNB',                 DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'INIT-FDUSD',                 DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'PORTAL-BNB',                 DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'PORTAL-BTC',                 DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'PROVE-FDUSD',                DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'QTUM-BTC',                   DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'RIF-BTC',                    DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'SHELL-FDUSD',                DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'STRAX-BTC',                  DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'TREE-FDUSD',                 DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'WAXP-BTC',                   DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'spot',               'W-BTC',                      DATE '2025-12-05' UNION ALL

    /* Binance 杠杆现货（当作 spot）2025-12-04 */
    SELECT 'binance',              'spot',               'WAXP-BTC',                   DATE '2025-12-04' UNION ALL
    SELECT 'binance',              'spot',               'VET-BTC',                    DATE '2025-12-04' UNION ALL

    /* Binance 永续合约下架 2025-12-05 */
    SELECT 'binance',              'perpetual',          'SXPUSDT',                    DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'perpetual',          'MILKUSDT',                   DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'perpetual',          'OBOLUSDT',                   DATE '2025-12-05' UNION ALL
    SELECT 'binance',              'perpetual',          'TOKENUSDT',                  DATE '2025-12-05' UNION ALL

    /* Binance 现货下架 2025-12-17 */
    SELECT 'binance',              'spot',               'FIS-USDT',                   DATE '2025-12-17' UNION ALL
    SELECT 'binance',              'spot',               'REI-USDT',                   DATE '2025-12-17' UNION ALL
    SELECT 'binance',              'spot',               'VOXEL-USDT',                 DATE '2025-12-17' UNION ALL

    /* ============================
       OKX 现货 USDⓈ 下架 2025-12-09
       ============================ */
    SELECT 'okx',                  'spot',               'ACA-USD',                    DATE '2025-12-09' UNION ALL
    SELECT 'okx',                  'spot',               'CLV-USD',                    DATE '2025-12-09' UNION ALL
    SELECT 'okx',                  'spot',               'PSTAKE-USD',                 DATE '2025-12-09' UNION ALL
    SELECT 'okx',                  'spot',               'RACA-USD',                   DATE '2025-12-09' UNION ALL

    /* OKX 现货 USDT 下架 2025-12-12 */
    SELECT 'okx',                  'spot',               'ACA-USDT',                   DATE '2025-12-12' UNION ALL
    SELECT 'okx',                  'spot',               'CLV-USDT',                   DATE '2025-12-12' UNION ALL
    SELECT 'okx',                  'spot',               'FOXY-USDT',                  DATE '2025-12-12' UNION ALL
    SELECT 'okx',                  'spot',               'PSTAKE-USDT',                DATE '2025-12-12' UNION ALL
    SELECT 'okx',                  'spot',               'RACA-USDT',                  DATE '2025-12-12' UNION ALL

    /* ============================
       Bybit 现货下架 2025-12-09
       ============================ */
    SELECT 'bybit',                'spot',               'ASRRUSDT',                   DATE '2025-12-09' UNION ALL
    SELECT 'bybit',                'spot',               'JEFFUSDT',                   DATE '2025-12-09' UNION ALL

    /* Bybit 永续 */
    SELECT 'bybit',                'perpetual',          'RIFUSDT',                    DATE '2025-12-01' UNION ALL
    SELECT 'bybit',                'perpetual',          'MYROUSDT',                   DATE '2025-12-01' UNION ALL
    SELECT 'bybit',                'perpetual',          'QUICKUSDT',                  DATE '2025-12-01' UNION ALL
    SELECT 'bybit',                'perpetual',          'MILKUSDT',                   DATE '2025-12-01' UNION ALL
    SELECT 'bybit',                'perpetual',          'ELXUSDT',                    DATE '2025-12-04' UNION ALL

    /* ============================
       Gate 永续 (2025-12-05)
       ============================ */
    SELECT 'gate',                 'perpetual',          'MYRO_USDT',                  DATE '2025-12-05' UNION ALL
    SELECT 'gate',                 'perpetual',          'GLMR_USDT',                  DATE '2025-12-05' UNION ALL
    SELECT 'gate',                 'perpetual',          'AUDIO_USDT',                 DATE '2025-12-05' UNION ALL
    SELECT 'gate',                 'perpetual',          'RAD_USDT',                   DATE '2025-12-05' UNION ALL
    SELECT 'gate',                 'perpetual',          'FLK_USDT',                   DATE '2025-12-05' UNION ALL

    /* Gate 永续此前下架 */
    SELECT 'gate',                 'perpetual',          'TQQQXUSDT',                  DATE '2025-11-20' UNION ALL

    /* Gate 现货回购下架 */
    SELECT 'gate',                 'spot',               'JAM-USDT',                   DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'ZP-USDT',                    DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'MOJO-USDT',                  DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'FLOAT-USDT',                 DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'UROLITHINA-USDT',            DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'POP-USDT',                   DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'DOSE-USDT',                  DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'WIFI-USDT',                  DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'GO-USDT',                    DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'ORDS-USDT',                  DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'LOOM-USDT',                  DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'SKI-USDT',                   DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'DRGN-USDT',                  DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'STND-USDT',                  DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'RLY-USDT',                   DATE '2025-12-03' UNION ALL
    SELECT 'gate',                 'spot',               'PWAR-USDT',                  DATE '2025-12-03' UNION ALL

    /* ============================
       Bitget 永续（不同日期）
       ============================ */
    SELECT 'bitget',               'perpetual',          'FHEUSDT',                    DATE '2025-12-02' UNION ALL
    SELECT 'bitget',               'perpetual',          'PUMPBTCUSDT',                DATE '2025-12-02' UNION ALL
    SELECT 'bitget',               'perpetual',          'FWOGUSDT',                   DATE '2025-12-02' UNION ALL
    SELECT 'bitget',               'perpetual',          'RIOTUSDT',                   DATE '2025-12-02' UNION ALL
    SELECT 'bitget',               'perpetual',          'XCXUSDT',                    DATE '2025-12-02' UNION ALL
    SELECT 'bitget',               'perpetual',          'IKAUSDT',                    DATE '2025-12-05' UNION ALL
    SELECT 'bitget',               'perpetual',          'AUDIOUSDT',                  DATE '2025-12-05' UNION ALL
    SELECT 'bitget',               'perpetual',          'FUELUSDT',                   DATE '2025-12-05' UNION ALL
    SELECT 'bitget',               'perpetual',          'SXPUSDT',                    DATE '2025-12-05' UNION ALL
    SELECT 'bitget',               'perpetual',          'FXSUSDT',                    DATE '2025-12-07' UNION ALL

    /* Bitget 现货下架（2025-12-05） */
    SELECT 'bitget',               'spot',               'NC-USDT',                    DATE '2025-12-05' UNION ALL
    SELECT 'bitget',               'spot',               'SKYAI-USDT',                 DATE '2025-12-05'
),

/* ================================
   1) KuCoin 合约最新版本
   ================================ */
kc_contracts AS (
    SELECT contract_symbol
    FROM (
        SELECT
            symbol AS contract_symbol,
            ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY kafka_timestamp DESC) rn
        FROM ods_ams_contract_rules_v5
        WHERE LOWER(platform)='kucoin'
    ) t
    WHERE rn = 1
),

/* ================================
   2) 指数成分 meta，清洗过格式
   ================================ */
meta_norm_clean AS (
  SELECT DISTINCT
    kc_contract_symbol,
    other_spot_norm_raw AS other_spot_norm,
    exch
  FROM (
    SELECT
      SPLIT_PART(SPLIT_PART(json_serialize(log), '"contract_symbol":"', 2), '"', 1)
      AS kc_contract_symbol,

      UPPER(REPLACE(REPLACE(
        SPLIT_PART(SPLIT_PART(json_serialize(log), '"subscribe_symbol":"', 2), '"', 1),
        '/', '-'), '_', '-')) AS other_spot_norm_raw,

      CASE
        WHEN LOWER(SPLIT_PART(SPLIT_PART(json_serialize(log), '"exchange_code":"', 2), '"', 1)) IN ('okex','okx') THEN 'okx'
        WHEN LOWER(SPLIT_PART(SPLIT_PART(json_serialize(log), '"exchange_code":"', 2), '"', 1)) = 'gateio' THEN 'gate'
        ELSE LOWER(SPLIT_PART(SPLIT_PART(json_serialize(log), '"exchange_code":"', 2), '"', 1))
      END AS exch
    FROM ods_futures_index_meta_probe_def_da
    WHERE json_serialize(log) LIKE '%"enable":1%'
  ) t
  WHERE other_spot_norm_raw ~ '^[A-Z0-9-]+$'
),

/* ================================
   3) 现货映射表
   ================================ */
spot_mapping AS (
  SELECT DISTINCT
    UPPER(REPLACE(REPLACE(trading_pair,'_','-'),'/','-'))  AS kucoin_spot_norm,
    UPPER(REPLACE(REPLACE(trading_pair_mapping,'_','-'),'/','-')) AS other_spot_norm,
    REPLACE(REPLACE(REPLACE(UPPER(trading_pair_mapping),'-',''),'_',''),'/','') AS other_spot_key,
    CASE
      WHEN LOWER(exchange) LIKE '%binance%' THEN 'binance'
      WHEN LOWER(exchange) LIKE '%okx%' OR LOWER(exchange) LIKE '%okex%' THEN 'okx'
      WHEN LOWER(exchange) LIKE '%gate%' THEN 'gate'
      WHEN LOWER(exchange) LIKE '%bybit%' THEN 'bybit'
      WHEN LOWER(exchange) LIKE '%bitget%' THEN 'bitget'
      WHEN LOWER(exchange) LIKE '%mexc%' THEN 'mexc'
      ELSE LOWER(exchange)
    END AS exch
  FROM risk_symbol_mapping
  WHERE symbol_type='SPOT'
),

/* ================================
   4) 下架表清洗
   ================================ */
delist_pairs_clean AS (
  SELECT
    d.*,
    UPPER(REPLACE(d.pair,'_','-')) AS pair_norm,
    LOWER(d.exchange) AS exchange_norm
  FROM delist_pairs d
),

/* ================================
   5) 受影响的 KC 合约（指数成分里有本次下架的外所现货）
   ================================ */
impacted_kc_contracts AS (
  SELECT DISTINCT mn.kc_contract_symbol
  FROM delist_pairs_clean d
  JOIN meta_norm_clean mn
    ON mn.other_spot_norm = d.pair_norm
   AND mn.exch           = d.exchange_norm
),

/* ================================
   6) 当前指数成分，Redshift-safe listagg
   ================================ */
kc_index_component_summary AS (
  SELECT
    t.kc_contract_symbol,
    LISTAGG(t.component, ',') WITHIN GROUP (ORDER BY t.component)
      AS current_index_components
  FROM (
    SELECT DISTINCT
        mn.kc_contract_symbol,
        (UPPER(mn.exch) || ':' || mn.other_spot_norm)::text AS component
    FROM meta_norm_clean mn
    JOIN impacted_kc_contracts ic ON mn.kc_contract_symbol = ic.kc_contract_symbol
  ) t
  GROUP BY t.kc_contract_symbol
),

/* ================================
   7) KC 合约 → KuCoin 自己的 spot
   ================================ */
kc_contract_spot_bridge AS (
  SELECT DISTINCT
    mn.kc_contract_symbol,
    sm.kucoin_spot_norm
  FROM meta_norm_clean mn
  JOIN spot_mapping sm
    ON mn.other_spot_norm = sm.other_spot_norm
   AND mn.exch           = sm.exch
),

/* ================================
   8) 找所有理论上“可新增”的外所
      — 但未被用作当前成分
      — 且未被下架
   ================================ */
raw_add_candidates AS (
  SELECT DISTINCT
    ks.kc_contract_symbol,
    sm.exch,
    sm.other_spot_norm
  FROM kc_contract_spot_bridge ks
  JOIN spot_mapping sm
    ON sm.kucoin_spot_norm = ks.kucoin_spot_norm
  WHERE sm.exch IN ('okx','binance','bybit','gate','bitget','mexc')
),

filtered_add_candidates AS (
  SELECT *
  FROM raw_add_candidates cand
  WHERE NOT EXISTS (
          SELECT 1 FROM meta_norm_clean exist
           WHERE exist.kc_contract_symbol = cand.kc_contract_symbol
             AND exist.exch              = cand.exch
             AND exist.other_spot_norm   = cand.other_spot_norm
        )
    AND NOT EXISTS (
          SELECT 1 FROM delist_pairs_clean dp
           WHERE dp.type='spot'
             AND dp.pair_norm = cand.other_spot_norm
             AND dp.exchange_norm = cand.exch
        )
),

/* ===================================================
   9) 行情有效性判断：类似“指数成分缺失监控”
   =================================================== */

rates_recent AS (
  SELECT
    REPLACE(REPLACE(REPLACE(UPPER(original_currency),'-',''),'_',''),'/','')
      AS other_spot_key,
    CASE
      WHEN LOWER(platform) LIKE '%binance%' THEN 'binance'
      WHEN LOWER(platform) LIKE '%okx%' OR LOWER(platform) LIKE '%okex%' THEN 'okx'
      WHEN LOWER(platform) LIKE '%gate%' THEN 'gate'
      WHEN LOWER(platform) LIKE '%bybit%' THEN 'bybit'
      WHEN LOWER(platform) LIKE '%bitget%' THEN 'bitget'
      WHEN LOWER(platform) LIKE '%mexc%' THEN 'mexc'
      ELSE LOWER(platform)
    END AS exch,
    CAST(coalesce(rate,'0') AS FLOAT) AS rate_f,
    CASE
      WHEN crawl_times LIKE '%T%' THEN to_timestamp(crawl_times,'YYYY-MM-DD"T"HH24:MI:SS')
      ELSE to_timestamp(crawl_times,'YYYY-MM-DD HH24:MI:SS')
    END AS ts
  FROM view_summary_rates
  WHERE CAST(coalesce(rate,'0') AS FLOAT) > 0
    AND (
          CASE
            WHEN crawl_times LIKE '%T%' THEN to_timestamp(crawl_times,'YYYY-MM-DD"T"HH24:MI:SS')
            ELSE to_timestamp(crawl_times,'YYYY-MM-DD HH24:MI:SS')
          END
        ) >= dateadd(minute,-60,getdate())
),

rates_joined AS (
  SELECT
    sm.other_spot_norm,
    sm.exch,
    r.rate_f,
    r.ts
  FROM rates_recent r
  JOIN spot_mapping sm
    ON r.other_spot_key = sm.other_spot_key
   AND r.exch          = sm.exch
),

live_spot_valid AS (
  SELECT other_spot_norm, exch
  FROM rates_joined
  GROUP BY other_spot_norm, exch
  HAVING COUNT(*) >= 2 AND (MAX(rate_f) > MIN(rate_f) OR COUNT(DISTINCT ts) >= 3)
),

/* ================================
   10) 可新增成分：必须同时满足
       - not in current constituents
       - not delisted
       - 有行情
   ================================ */
valid_add_candidates AS (
  SELECT DISTINCT
    f.kc_contract_symbol,
    f.exch,
    f.other_spot_norm
  FROM filtered_add_candidates f
  JOIN live_spot_valid lv
    ON lv.other_spot_norm = f.other_spot_norm
   AND lv.exch           = f.exch
),

kc_index_add_candidates AS (
  SELECT
    t.kc_contract_symbol,
    LISTAGG(t.component, ',') WITHIN GROUP (ORDER BY t.component)
      AS addable_index_components
  FROM (
    SELECT DISTINCT
        kc_contract_symbol,
        (UPPER(exch) || ':' || other_spot_norm)::text AS component
    FROM valid_add_candidates
  ) t
  GROUP BY t.kc_contract_symbol
)

/* ==========================
   最终输出
   ========================== */
SELECT
    d.exchange,
    d.type,
    d.pair AS delist_pair,
    d.delist_time,

    kc.contract_symbol AS kc_contract_match,
    mn.kc_contract_symbol AS kc_index_contract,
    sm.kucoin_spot_norm AS kc_index_spot,

    comp.current_index_components,

    CASE
      WHEN d.type='spot'
       AND mn.kc_contract_symbol IS NOT NULL
       AND d.pair_norm = mn.other_spot_norm
       AND d.exchange_norm = mn.exch
      THEN UPPER(mn.exch) || ':' || mn.other_spot_norm
      ELSE NULL
    END AS removable_index_component,

    addc.addable_index_components

FROM delist_pairs_clean d
LEFT JOIN kc_contracts kc
   ON UPPER(kc.contract_symbol) = UPPER(d.pair)

LEFT JOIN meta_norm_clean mn
   ON mn.other_spot_norm = d.pair_norm
  AND mn.exch = d.exchange_norm

LEFT JOIN spot_mapping sm
   ON mn.other_spot_norm = sm.other_spot_norm
  AND mn.exch = sm.exch

LEFT JOIN kc_index_component_summary comp
   ON comp.kc_contract_symbol = mn.kc_contract_symbol

LEFT JOIN kc_index_add_candidates addc
   ON addc.kc_contract_symbol = mn.kc_contract_symbol

ORDER BY d.exchange, d.type, d.pair
LIMIT 1001
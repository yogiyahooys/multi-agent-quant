# Riset strategi trading — update 2026-12-28

## Eksekusi dan verifikasi run ini

- Sumber publik TSG diperiksa ulang pada 2026-12-28. Temuan baru yang paling siap diformalkan adalah artikel Order Block Trading Strategy: The 3-Candle Confirmation (Ben Losier, 2026-12-03).
- Branch riset: `research/audit-backtest-engine-20261227`; PR #1 tetap OPEN dan belum merge: https://github.com/yogiyahooys/multi-agent-quant/pull/1
- Head branch saat pemeriksaan: `c016889eab5dd98556d543b71a75c47a50310e89`. CI push terbaru run #106 sukses: research-engine, TL1 same-data replay, dan pre-2026 strategy validation semuanya SUCCESS. Workflow: https://github.com/yogiyahooys/multi-agent-quant/actions/runs/52057115899
- Branch dan master telah divergen: 61 commit ahead dan 7 behind; merge tidak dilakukan. Perubahan master harus direkonsiliasi secara hati-hati sebelum merge.
- Railway project AI Trading Research Lab: service research-api LIVE/ONLINE, deployment terakhir SUCCESS (2026-12-25), 1 replica, tidak ada pending changes atau failure. Belum ada deployment baru pada run ini.
- Browser fetch ke URL API gagal di web tool. Pemeriksaan endpoint langsung dari perangkat lokal masih berjalan/tidak terkonfirmasi pada saat catatan ini dibuat. Karena itu tidak ada klaim API /health atau OpenAPI berhasil diuji pada run ini.
- Tidak ada trade live, perubahan MT5, atau perubahan konfigurasi/secret.

## Sumber baru yang diverifikasi

### TSG Order Block — 3-Candle Confirmation
URL: https://tradingstrategyguides.com/order-block-trading-strategy/
Tanggal artikel: 2026-12-03.

Fakta sumber:
1. Bullish OB adalah candle merah terakhir sebelum displacement bullish; bearish OB adalah kebalikannya.
2. Displacement: body candle minimal 2 kali rata-rata body 20 candle sebelumnya, dan close menembus high candle OB (bearish: close menembus low candle OB).
3. OB dipilih sebagai candle berlawanan terakhir di antara tiga candle sebelum displacement.
4. Zona OB adalah seluruh rentang low-high candle OB.
5. Entry bullish: candle 1 retest/tap zona; candle 2 tidak close di bawah zona; candle 3 close di atas high candle 1; entry pada close candle 3. Bearish dibalik.
6. Stop berada di luar zona dan di luar ketiga candle konfirmasi; target 2R.
7. Artikel menyebut 5-minute study pada 30 saham/fund besar AS selama 59 sesi: 9,834 OB; 6,654 retest; 2,883 held dan 3,422 failed (angka kategori yang ditampilkan tidak menjumlah ke total retest, sehingga perlu dicatat sebagai ketidaksesuaian tabel/angka sumber, bukan dibetulkan dengan tebakan).
8. Blind first-tap entry menghasilkan sekitar -11R per 100 trades; konfirmasi menghasilkan sekitar +1R per 100 trades sebelum komisi/slippage. Ini hasil studi artikel, bukan hasil backtest kita dan bukan edge setelah biaya.
9. 1,437 trade terkonfirmasi; retest cepat dalam tiga candle lebih sering bertahan; gabungan FVG + liquidity sweep tidak meningkatkan base rate pada sampel tersebut.

Belum ditentukan oleh sumber dan harus diberi label asumsi saat implementasi:
- Definisi rata-rata body (SMA 20 candle penuh sebelum displacement; body = abs(close-open)).
- Penanganan beberapa OB kandidat di tiga candle sebelumnya (pilih candle paling dekat ke displacement).
- First retest only, batas umur zona, dan aturan apakah candle retest yang sama boleh dihitung sebagai candle 1.
- Urutan candle 1/2/3 harus ketat berurutan; entry setelah close candle 3, fill pada open candle berikutnya agar tidak lookahead.
- Stop tepat di luar ekstrem gabungan zona dan tiga candle konfirmasi; buffer tambahan belum ditentukan.
- Risiko dihitung dari actual adverse fill ke stop; target 2R ditetapkan berdasarkan risiko awal. Stop-first jika stop dan target tersentuh pada candle yang sama.
- Timeframe/instrumen untuk strategi trading tidak ditentukan universal. Studi sumber hanya 5m saham/fund AS; jangan menganggapnya hasil untuk Binance futures atau MT5.

### TSG Fibonacci Trend Line Strategy
URL: https://tradingstrategyguides.com/fibonacci-trend-line-strategy/

Fakta yang berhasil diverifikasi:
- Trendline harus bertemu harga ketika retracement berada di area 38.2%–61.8%.
- BUY: tunggu candle close di atas 38.2% atau 50%, tergantung zona sentuh; SELL kebalikannya.
- Bila harga menembus 61.8%, tunggu close kembali di atas 50% (contoh bullish) sebelum entry.
- Stop disesuaikan dengan struktur support/resistance sebelumnya; contoh menempatkan di antara 50% dan 61.8%.
- Bagian Fibonacci Channel yang terpisah: tambah posisi saat 50% tersentuh; pindahkan stop posisi pertama ke 38%; ketika 78% tersentuh pindahkan stop ke 50%; exit keduanya saat 100% tersentuh.
- Artikel mencampur strategi trendline+retracement dan strategi channel; keduanya harus menjadi dua definisi terpisah, bukan dideduplikasi menjadi satu setup.
- Anchor swing, timeframe, instrumen, tolerance trendline, dan semua detail manajemen risiko belum sepenuhnya objektif.

### TSG Gartley
URL: https://tradingstrategyguides.com/gartley-harmonic-pattern-trading-strategy/
Tanggal: 2024-05-21.

Fakta sumber:
- Gartley: B = 0.618 XA; BC = 0.382–0.786 AB; D target 1.27–1.618 extension AB atau ideal 0.786 XA; artikel juga menyebut AB=CD sebagai ideal symmetry.
- Entry bullish di D; bisa direct level, reversal candle, atau momentum/trendline break. Contoh entry antara 1.272–1.618 extension AB atau saat 1.272 tercapai.
- Stop di bawah X; target adalah jarak harga XA diproyeksikan dari D.
- Artikel mengandung potensi ketegangan antara batas CD extension AB dan D retracement XA; jangan menyatukan keduanya tanpa eksperimen versi terpisah.
- Bat pada artikel yang sama: B 0.382 atau 0.50 XA (tidak lebih dari 0.618); D 0.886 XA; CD lebih panjang daripada AB. Entry/exit detail Bat tidak sejelas Gartley dan harus diekstrak/ditandai sebelum tes.

### Sumber pembanding harmonic umum
- FTMO Academy: https://academy.ftmo.com/en/courses/technical-analysis-of-financial-markets/chart-patterns-trading/harmonic-patterns
- IG: https://www.ig.com/uk/learn/trading/top-7-harmonic-patterns-every-trader-should-know-210608
- Titan FX: https://research.titanfx.com/technical-analysis/fibonacci/what-is-harmonic-patterns
Sumber pembanding menunjukkan rasio dan aturan PRZ antar penerbit tidak selalu identik. Prioritas spesifikasi tetap artikel TSG yang sedang diuji; pembanding hanya digunakan untuk menandai konflik definisi, bukan mengganti aturan TSG diam-diam.

## Hasil riset/backtest yang sudah tersimpan dan tetap berlaku

Sumber angka lengkap: `research/audits/2026-12-27-tl2-crab-pre2026-validation.md` dan `research/audits/2026-12-27-backtest-engine-remediation.md`.

- Data: Binance USD-M BTCUSDT perpetual 1h. Training 2023–2024 (17,544 bar); validation 2025-01-01 sampai 2025-12-26 (8,640 bar). 2026 tidak dipakai untuk validasi strategi.
- Biaya simulasi: 5 bps fee + 2 bps slippage per sisi. Funding dan spread/order-book impact historis belum dimasukkan.
- TL1 validation: 60 trade; win rate 1.67%; PF 0.0663; net -90.2821R; expectancy -1.5047R/trade; 95% block-bootstrap expectancy interval [-1.74335, -1.19955]. Ini menolak spesifikasi TL1 pada sampel tersebut, bukan semua variasi trendline.
- TL2-A wick: 9 trade, semua rugi; body: 2 trade, semua rugi. Sampel terlalu kecil.
- CRAB-A TP1: 69 trade; PF 0.9715; net -1.0880R; expectancy -0.0158R; interval [-0.32106, 0.36480].
- CRAB-A TP2: 68 trade; PF 1.0596; net +2.5283R; expectancy +0.0372R; interval [-0.34632, 0.53604], sementara training materially negative. Tidak ada bukti edge.
- TL1 same-data engine audit: 8,760 bar; 60 trade pada kedua engine; legacy -112.756R vs remediated -83.1609R. Audit rekonsiliasi engine, bukan bukti strategi menguntungkan.
- Semua varian tetap NOT SELECTED. Jangan optimasi parameter di validation atau membuka 2026 holdout.

## Status dan langkah berikutnya

1. Lengkapi deduplikasi seluruh arsip TSG dengan index URL/canonical title/date/category; inventaris saat ini masih incremental, belum exhaustive.
2. Formalkan OB-3C sebagai strategi baru yang terpisah dari OB lama/ICT OB. Tulis aturan sumber dan asumsi ke spec terpisah, lalu unit test tanpa lookahead.
3. Ambil data multi-instrumen/timeframe Binance USD-M dengan manifest/hash; jangan labeli sebagai MT5/XAUUSD.
4. Sebelum validasi, daftarkan protokol train/validation dan biaya termasuk funding, spread serta slippage berbasis data yang tersedia.
5. Replikasi TL1/TL2/CRAB/OB pada instrumen/timeframe lain. Jangan menyentuh holdout 2026 sebelum seluruh definisi dan parameter dibekukan.
6. Periksa API live secara langsung dari host setelah pemeriksaan perangkat selesai; endpoint strategi Crab/OB belum boleh dianggap tersedia hanya karena API health service online.
7. Rekonsiliasi 7 commit master yang belum ada di branch; jangan merge PR sampai perbedaan, preview Cloudflare yang gagal, dan dampak deploy hook dipahami.

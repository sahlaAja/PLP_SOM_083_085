# Perbandingan Static Code Analysis: Poin 3 dan Poin 4 (`order_management.py`)

## 1. Ringkasan Hasil Eksekusi

| Aspek | Poin 3 (`parse_tree/code_analyzer.py`) | Poin 4 (`dsl_pipeline/main.py`) |
| :--- | :--- | :--- |
| **Pendekatan** | Analisis langsung struktur parse tree / CST dengan aturan pemeriksaan terintegrasi | Pipeline modular berbasis **Tree-sitter** (CST extractor) + **Lark DSL** (parser & interpreter) + **Evaluator & Report** |
| **Jumlah Temuan / Aturan** | 6 temuan semantik (`[TYPE]`, `[ATTRIBUTE]`, `[SCOPE]`) | 13 aturan DSL dievaluasi (`10 PASS`, `3 FAIL`, `0 ERROR`) |
| **Temuan Isu Tipe Numerik** | Baris 48 (`call`), Baris 76 (`binary_operator`), Baris 76 (`return_statement`) | Baris 48 (`CALL_ARGS NUMERIC_COMPATIBLE`), Baris 76 (`NUMERIC_OP`), Baris 76 (`RETURN TYPE float`) |
| **Temuan Non-Numerik** | Baris 53 (`ATTRIBUTE` pada `Order`), Baris 65 (`SCOPE` pada `order_status`), Baris 73 (`ATTRIBUTE` pada `Product`) | Tidak dicakup karena DSL berfokus pada aturan tipe & operasi numerik |

## 2. Kesamaan Temuan Utama
Kedua pendekatan sama-sama mendeteksi tiga pelanggaran tipe numerik yang sama pada `order_management.py`:
1. **Baris 48 (`Order.calculate_tax`)**: Argumen `"0.11"` bertipe `str` diberikan ke parameter numerik `tax_rate: float` (`CALL_ARGS NUMERIC_COMPATIBLE` pada Poin 4; `[TYPE] call` pada Poin 3).
2. **Baris 76 (`calculate_bulk_price`)**: Operasi penjumlahan `'+'` mencampur `str` dan `float` pada `"Total: " + total` (`NUMERIC_OP` pada Poin 4; `[TYPE] binary_operator` pada Poin 3).
3. **Baris 76 (`calculate_bulk_price`)**: Nilai return bertipe `str` tidak sesuai dengan target tipe `float` (`RETURN TYPE float` pada Poin 4; `[TYPE] return_statement` pada Poin 3).

## 3. Perbedaan & Kelebihan Masing-Masing
- **Keunggulan Poin 3**: Menangkap masalah di luar aturan numerik DSL, seperti akses atribut yang tidak ada (`order.id`, `product.quantity`) dan identifier di luar scope (`order_status`).
- **Keunggulan Poin 4**: Aturan pemeriksaan bersifat deklaratif melalui DSL (`CHECK FUNCTION ... REQUIRE ... END`) dan terpisah dari proses ekstraksi CST (`treesitter/`) maupun pelaporan (`reports/`), sehingga lebih mudah ditambah, diubah, dan dipelihara untuk skenario aturan baru.
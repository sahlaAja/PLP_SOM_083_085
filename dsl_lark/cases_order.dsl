# ==========================================
# TEST 1: KASUS VALID (memastikan sintaks benar)
# ==========================================

var product_id: int = 101
var total: float = 0.0

func calculate_tax(rate: float) -> float: return rate * 100

call calculate_tax(0.11)


# ==========================================
# TEST 2: PROMOSI NUMERIK (Konversi INT -> FLOAT)
# ==========================================

var price: float = 7500000
var discount: float = 10


# ==========================================
# TEST 3: ERROR DARI ORDER_MANAGEMENT.PY (Ketidaksesuaian tipe)
# ==========================================

# Baris 48: String dikirim ke parameter float
call calculate_tax("0.11")

# Baris 76: Operasi string + float sebagai argumen fungsi
call print("Total: " + total)

# Baris 76: Operasi string + float pada return
func total_label() -> float: return "Total: " + total


# ==========================================
# TEST 4: KASUS KHUSUS NUMERIK (FLOAT -> INT)
# ==========================================

# Float dimasukkan ke variabel int
var quantity: int = 2.5

# Hasil pembagian bertipe float dimasukkan ke int
var hasil_bagi: int = 10 / 2

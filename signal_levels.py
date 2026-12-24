def hesapla_seviyeler(giris, mum_yuksek, mum_dusuk, al):
    mum_boyu = mum_yuksek - mum_dusuk
    if mum_boyu <= 0:
        raise ValueError("Sinyal mumunun boyu sifirdan buyuk olmali")

    if al:
        return mum_dusuk, giris + mum_boyu, giris + 2 * mum_boyu, giris + 3 * mum_boyu
    return mum_yuksek, giris - mum_boyu, giris - 2 * mum_boyu, giris - 3 * mum_boyu

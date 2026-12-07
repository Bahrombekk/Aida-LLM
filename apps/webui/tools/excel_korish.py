"""
title: Excel ko'rinishi (Aida)
description: Ishchi Excel faylini chat ichida jadval ko'rinishida ochadi (varaqlar, ranglar, hisoblangan formulalar).
version: 1.0
"""
import json
import os
import re

from fastapi.responses import HTMLResponse

FAYLLAR = os.environ.get("AIDA_FAYLLAR_UI", "/fayllar")


class Tools:
    def excel_korish(self, fayl_nomi: str) -> str:
        """
        Excel faylini chatning o'zida, Excel'dagidek jadval ko'rinishida ochadi (varaq tablari, ustun harflari, qator
        raqamlari, ranglar, formulalar natijasi). Excel fayl yaratilgandan yoki tahrirlangandan keyin HAR SAFAR chaqir —
        foydalanuvchi faylni yuklab olmasdan ko'radi. Ko'rinishni aida_excel funksiyalari (ishchi, tahrir, ustun_qosh,
        qator_qosh, qator_ochir, varaq_yoz, hisobot, shablon_toldir) avtomatik yangilaydi.
        :param fayl_nomi: Fayl nomi, masalan "murakkab_yuk.xlsx" (aida_excel chop etgan nom; papka yo'lisiz).
        """
        nom = os.path.basename(fayl_nomi.strip())
        if not re.fullmatch(r"[A-Za-z0-9_.-]+\.(xlsx|xlsm)", nom):
            return json.dumps({"xato": f"Noto'g'ri fayl nomi: {fayl_nomi}"}, ensure_ascii=False)
        yol = os.path.join(FAYLLAR, ".korish", nom + ".html")
        if not os.path.exists(yol):
            return json.dumps({"xato": f"{nom} uchun ko'rinish topilmadi. Avval execute_code da "
                                        f"from aida_excel import korish; korish('/workspace/fayllar/{nom}') ni chaqir."},
                              ensure_ascii=False)
        sahifa = open(yol, encoding="utf-8").read()
        return (HTMLResponse(content=sahifa, headers={"Content-Disposition": "inline"}),
                f"{nom} jadvali chatda foydalanuvchiga ko'rsatildi. Uni matnda qayta chiqarma — faqat qisqa izoh va "
                f"yuklab olish havolasini ber.")

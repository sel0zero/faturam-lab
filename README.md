# faturam-lab

Kasitli olarak zafiyetli, kurgusal bir B2B fatura portali (**Faturam**). Amac: web
guvenligini uygulamali ogrenmek — her zafiyeti kir, PoC yaz, sonra `fixed` dalinda duzelt.

> **Yalnizca kendi calistirdigin konteynerlari hedefle.** Bu uygulama savunmasiz olacak
> sekilde yazilmistir; internete acik hicbir yerde calistirma.

## Zafiyet matrisi

| ID | Zafiyet | Ciddiyet | WSTG | Durum |
| --- | --- | --- | --- | --- |
| LAB-01 | SQL injection (login) | Kritik | WSTG-INPV-05 | main'de acik |
| LAB-02 | IDOR (fatura) | Yuksek | WSTG-ATHZ-04 | main'de acik |
| LAB-03 | SSRF (avatar) | Yuksek | WSTG-INPV-11 | main'de acik |
| LAB-04 | Yaris durumu (kupon) | Orta | WSTG-BUSL-09 | main'de acik |
| LAB-05 | JWT alg=none | Yuksek | WSTG-SESS-10 | main'de acik |
| LAB-06 | Komut enjeksiyonu (export) | Yuksek | WSTG-INPV-12 | main'de acik |
| LAB-07 | Path traversal (download) | Orta | WSTG-ATHZ-01 | main'de acik |

## Kurulum

```bash
docker compose up --build
# http://localhost:8080  ->  alice@corp.test / alice123
```

## Dallar

- `main`  : zafiyetli surum
- `fixed` : her zafiyetin duzeltilmis hali (farklar `DIFFS.md`'de)

## Mimari

`web` (Flask, port 8080) dis uygulama. `internal` servis (port 5001) disariya
**publish edilmez**; yalnizca `web` konteyneri icinden erisilir, SSRF'in gercek hedefidir.

## Lisans

MIT

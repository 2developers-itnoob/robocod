sekund_v_hodine = 3600

odpoved_senzoru = input("Rychlost v km/s? ")
rychlost_v_km_za_sekundu = float(odpoved_senzoru.replace(",", "."))

rychlost_v_km_za_hodinu = round(rychlost_v_km_za_sekundu * sekund_v_hodine)

print(f"Letíme rychlostí {rychlost_v_km_za_hodinu} km/h.")

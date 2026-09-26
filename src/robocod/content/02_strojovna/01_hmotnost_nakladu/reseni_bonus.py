pocet_kontejneru = 3
hmotnost_kontejneru = 250
hmotnost_nahradniho_motoru = 400
hmotnost_robota = 85

celkova_hmotnost_nakladu = (
    pocet_kontejneru * hmotnost_kontejneru + hmotnost_nahradniho_motoru + hmotnost_robota
)

print(f"Celková hmotnost nákladu: {celkova_hmotnost_nakladu} kg")

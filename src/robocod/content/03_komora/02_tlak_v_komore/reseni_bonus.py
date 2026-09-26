tlak_v_komore = int(input("Tlak v komoře (kPa)? "))

if tlak_v_komore < 30:
    print("NEBEZPEČÍ! Komora netěsní!")
elif tlak_v_komore < 90:
    print("Podtlak! Napouštím vzduch.")
elif tlak_v_komore > 110:
    print("Přetlak! Vypouštím vzduch.")
else:
    print("Tlak v normě.")

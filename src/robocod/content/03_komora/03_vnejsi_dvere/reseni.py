tlak_v_komore = int(input("Tlak v komoře (kPa)? "))
hladina_kysliku = int(input("Kyslík ve skafandru (%)? "))

if 90 <= tlak_v_komore <= 110 and hladina_kysliku >= 20:
    print("Otevírám vnější dveře.")
else:
    print("Dveře zůstávají zavřené.")

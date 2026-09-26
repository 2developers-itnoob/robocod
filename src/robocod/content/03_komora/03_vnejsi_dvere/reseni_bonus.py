tlak_v_komore = int(input("Tlak v komoře (kPa)? "))
hladina_kysliku = int(input("Kyslík ve skafandru (%)? "))
nouzovy_kod = input("Nouzový kód? ")

bezpecne_venku = 90 <= tlak_v_komore <= 110 and hladina_kysliku >= 20

if bezpecne_venku or nouzovy_kod == "NOUZE":
    print("Otevírám vnější dveře.")
else:
    print("Dveře zůstávají zavřené.")

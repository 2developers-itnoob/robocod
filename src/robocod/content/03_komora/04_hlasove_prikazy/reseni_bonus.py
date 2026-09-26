prikaz_posadky = input("Příkaz? ")

match prikaz_posadky.lower():
    case "otevrit":
        print("Otevírám dveře komory.")
    case "zavrit":
        print("Zavírám dveře komory.")
    case "stav":
        print("Komora je připravena.")
    case _:
        print("Neznámý příkaz.")

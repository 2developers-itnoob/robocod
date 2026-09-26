hladina_kysliku = int(input("Kyslík ve skafandru (%)? "))

if hladina_kysliku >= 20:
    print("Kyslík v pořádku, otevírám dveře.")
    if hladina_kysliku < 40:
        print("Pozor, kyslíku je méně než 40 %.")
else:
    print("Málo kyslíku! Dveře zůstávají zavřené.")

# Robocod na Raspberry Pi (a hraní odkudkoli)

Robocod poběží na Raspberry Pi nonstop a připojíš se k němu vzdálenou plochou
z počítače, notebooku nebo tabletu – doma i mimo domov.

## Co je potřeba

- **Raspberry Pi 4 nebo 5** (Pi 3 půjde taky, jen pomaleji), ideálně 2 GB RAM a víc.
- **64bitový Raspberry Pi OS s grafickým prostředím („with desktop“), založený na Debianu 13 „Trixie“.**
  Starší verze (Bookworm) nestačí: knihovna PySide6 pro ARM potřebuje glibc 2.39.
  Verzi zjistíš příkazem `cat /etc/os-release` – musí tam být `VERSION_CODENAME=trixie` (nebo novější).
  Když máš starší systém, nahraj nový přes [Raspberry Pi Imager](https://www.raspberrypi.com/software/).

## 1. Dostat Robocod na Pi

Nejpohodlnější je mít Robocod na GitHubu – na PC pak jen pushneš změny a na Pi je stáhneš.

```bash
git clone https://github.com/2developers-itnoob/robocod.git ~/robocod
cd ~/robocod
bash scripts/instalace_pi.sh
```

Skript zkontroluje systém, doinstaluje potřebné balíčky, vytvoří virtuální prostředí
a přidá Robocod do nabídky i na plochu.

**Aktualizace** na novou verzi – stačí skript spustit znovu, sám udělá `git pull`:

```bash
cd ~/robocod && bash scripts/instalace_pi.sh
```

## 2. Připojení odkudkoli: Raspberry Pi Connect

[Raspberry Pi Connect](https://www.raspberrypi.com/software/connect/) je oficiální služba zdarma:
plochu Pi uvidíš v prohlížeči odkudkoli, bez nastavování routeru.

Na Pi:

```bash
sudo apt install rpi-connect
rpi-connect on
rpi-connect signin
```

Otevře se odkaz – přihlas se (nebo si založ) Raspberry Pi ID. Pak na jakémkoli zařízení
otevři **connect.raspberrypi.com**, vyber svoje Pi a zvol **Screen sharing**.

Alternativy: VNC (Raspberry Pi OS má vestavěný server, zapneš v `raspi-config` →
Interface Options → VNC) – ten ale mimo domácí síť potřebuje VPN, třeba Tailscale.

## 3. Tipy pro hraní přes vzdálenou plochu

- V Robocodu vypni **animace pozadí** (tlačítko `⋯` vpravo nahoře). Hvězdy a plameny motorů
  se jinak neustále překreslují a vzdálená plocha pak zbytečně posílá data.
- Postup hry se ukládá na Pi do `~/.local/share/robocod/postup.json`. Ať se připojíš odkudkoli,
  pokračuješ tam, kde jsi skončil(a).
- Pi může běžet nonstop; Robocod stačí nechat otevřený, nebo ho spouštět po připojení z plochy.

## Když něco nejde

| Problém | Řešení |
|---|---|
| `pip` hlásí, že nenašel PySide6 | Systém je 32bitový nebo starší než Trixie – viz „Co je potřeba“. |
| Okno se neotevře, chyba `xcb` / `wayland` | Spouštíš Robocod bez grafického prostředí (třeba přes SSH). Spusť ho z plochy Pi. |
| Chybí písmena s háčky | `sudo apt install fonts-dejavu` |

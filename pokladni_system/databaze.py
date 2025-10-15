import sqlite3
import os
from datetime import datetime

# Definice cesty k databázi.
# Sestaví cestu tak, aby soubor 'pokladna.db' byl ve složce 'data',
# která je o úroveň výš než aktuální soubor.
DB_CESTA = os.path.join(os.path.dirname(__file__), '..', 'data', 'pokladna.db')


class SpravceDatabaze:
    """
    Třída pro kompletní správu databáze SQLite.
    Zajišťuje připojení, vytváření struktury a základní operace s daty.
    """

    def __init__(self, cesta_k_db=DB_CESTA):
        """
        Konstruktor třídy.

        Args:
            cesta_k_db (str): Cesta k souboru SQLite databáze.
        """
        self.cesta_k_db = cesta_k_db
        # Zajistí, že složka 'data' existuje.
        os.makedirs(os.path.dirname(cesta_k_db), exist_ok=True)

    def pripoj(self):
        """
        Vytvoří a vrátí připojení k databázi.
        Pokud databáze neexistuje, bude vytvořena.
        """
        try:
            pripojeni = sqlite3.connect(self.cesta_k_db)
            pripojeni.row_factory = sqlite3.Row  # Umožní přistupovat k sloupcům podle názvu
            return pripojeni
        except sqlite3.Error as e:
            print(f"Chyba při připojování k databázi: {e}")
            return None

    def vytvor_strukturu(self):
        """
        Vytvoří všechny potřebné tabulky, pokud ještě neexistují.
        Tato metoda se volá při prvním spuštění aplikace.
        """
        sql_skripty = [
            """
            CREATE TABLE IF NOT EXISTS uzivatele (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                jmeno TEXT NOT NULL UNIQUE,
                role TEXT NOT NULL CHECK(role IN ('admin', 'vedouci', 'pokladni')),
                pin_hash TEXT,
                heslo_hash TEXT,
                rfid_id TEXT UNIQUE,
                aktivni INTEGER NOT NULL DEFAULT 1
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS produkty (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kod TEXT NOT NULL UNIQUE,
                nazev TEXT NOT NULL,
                cena REAL NOT NULL,
                dph INTEGER NOT NULL DEFAULT 21,
                skladem_ks REAL NOT NULL DEFAULT 0,
                min_skladem_ks REAL NOT NULL DEFAULT 0,
                datum_expirace DATE,
                obrazek_cesta TEXT
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS prodeje (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uzivatel_id INTEGER NOT NULL,
                celkova_cena REAL NOT NULL,
                zpusob_platby TEXT NOT NULL CHECK(zpusob_platby IN ('hotove', 'karta', 'mix')),
                datum_cas DATETIME NOT NULL,
                FOREIGN KEY (uzivatel_id) REFERENCES uzivatele (id)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS polozky_prodeje (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prodej_id INTEGER NOT NULL,
                produkt_id INTEGER NOT NULL,
                mnozstvi REAL NOT NULL,
                cena_za_kus REAL NOT NULL,
                FOREIGN KEY (prodej_id) REFERENCES prodeje (id),
                FOREIGN KEY (produkt_id) REFERENCES produkty (id)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS nastaveni (
                klic TEXT PRIMARY KEY,
                hodnota TEXT NOT NULL
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS logy_aktivit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uzivatel_id INTEGER,
                akce TEXT NOT NULL,
                detail TEXT,
                datum_cas DATETIME NOT NULL,
                FOREIGN KEY (uzivatel_id) REFERENCES uzivatele (id)
            );
            """
        ]

        pripojeni = self.pripoj()
        if not pripojeni:
            return

        try:
            kurzor = pripojeni.cursor()
            for skript in sql_skripty:
                kurzor.execute(skript)

            # Vložení výchozího administrátora, pokud žádný neexistuje
            kurzor.execute("SELECT COUNT(*) FROM uzivatele WHERE role = 'admin'")
            if kurzor.fetchone()[0] == 0:
                print("Vytvářím výchozího administrátora...")
                # V reálné aplikaci by heslo/pin mělo být hashované!
                kurzor.execute("""
                    INSERT INTO uzivatele (jmeno, role, pin_hash) 
                    VALUES ('admin', 'admin', '1234')
                """)

            pripojeni.commit()
            print("Struktura databáze byla úspěšně vytvořena/ověřena.")

        except sqlite3.Error as e:
            print(f"Chyba při vytváření struktury databáze: {e}")
        finally:
            if pripojeni:
                pripojeni.close()


# --- Příklad použití ---
if __name__ == '__main__':
    # Tento blok kódu se spustí pouze tehdy, když spustíte tento soubor přímo.
    # Slouží k otestování a prvotní inicializaci databáze.
    print("Spouštím inicializaci databáze...")
    db_spravce = SpravceDatabaze()
    db_spravce.vytvor_strukturu()
    print("\nProces dokončen. Zkontrolujte složku 'data', měl by v ní být soubor 'pokladna.db'.")


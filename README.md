# MyWardrobe - CATAN.IA AI Student Challenge 2026

Traccia sceta: **Traccia 3**.

## 📋 Descrizione
**MyWardrobe** è un guardaroba digitale basato sull'Intelligenza Artificiale, pensato per aiutare gli utenti a organizzare i propri vestiti e ricevere consigli di stile personalizzati. L'applicazione è divisa in 3 sezioni:
- home: schermata home molto semplice che mostra il valore totale del guardaroba (dato dalla somma dei prezzi di tutti i capi) e il capo più utilizzato con le sue specifiche e un riassunto dei capi presenti in vetrina.
- vetrina: Permette di visualizzare tutti i capi presenti nell'armadio con foto e caratteristiche specifiche di ciascuno. Si può aggiungere un capo cliccando su 'Nuovo Capo' in fondo alla pagina, completando il form che apparirà. Si può anche eliminare un capo cliccando sull'icona del cestino in cima al riquadro del capo stesso.
- outfit: Grazie a questa sezione è possibile creare degli outfit in modo manuale (selezionando i capi uno per uno) oppure tramite uno stilista AI che, basandosi sui capi presenti nel guardaroba genererà un outfit perfetto in base alla richiesta dell'utente. L'AI permette in oltre di scegliere il proprio outfit in base alla porpria armocromia infatti l'AI appena attivata la conversazione chiede all'utente di inserire i prori capri in base ai propri colori naturali (in particolare colore di capelli, occhi e carnagione) per poter generare un outfit che valorizzi al meglio il cliente.

## 🛠️ Stack Tecnologico
Per la realizzazione di questo progetto sono state adoperate le seguenti tecnologie:
* **Backend**: Python (FastAPI).
* **Frontend**: JavaScript, HTML e CSS (Bootstrap).
* **DB**: Supabase.
* **IA**: Mistral.

## 🚀 Come avviare l'app
Per avviare l'app in locale è necessario eseguire i seguenti step:

### 1. Clonazione:
   
È necessario scaricare i file sul proprio dispositivo clonando la repository tramite terminale:
```bash
git clone <https://github.com/sciarroneroberta-cpu/MyWadrobApp>
```
Successivamente spostarsi dentro la cartella appena clonata 
```bash
cd MyWardrobApp
```

### 2. Installazione dipendenze:
   
Assicurati di avere Python installato sul tuo sistema. Installa tutte le dipendenze del backend tramite il comando:
```bash
pip install -r backend/requirements.txt
```

### 3. Configurazione:
   
All'interno della cartella `backend`, crea un file chiamato `.env`. Apri il file con un editor di testo e inserisci l'url e le chiavi Supabase ed anche l'API KEY di Mistral.
```

### 4. Avvio Server:
   
Dal terminale, spostati dentro la cartella `backend`:
```bash
cd backend
```
Avvia il server tramite il comando:
```bash
python main.py
```




### 5. Esecuzione:
   
Una volta avviato il backend con successo (FastAPI servirà automaticamente anche i file frontend), apri il browser e digita l'indirizzo:
```
http://localhost:3000
```

## 📱 Come usare l'app
- **Registrazione/Login**: Crea un account inserendo la tua email e una password per avere il tuo guardaroba personale sincronizzato e salvato sul cloud in modo sicuro.

## ⚠️ Attenzione
Le API key reali non sono presenti nella repository per motivi di sicurezza.
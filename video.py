import os
import subprocess
import re
from datetime import datetime
import pytz

# --- CONFIGURAZIONE ---
INPUT_DIR = './input'
OUTPUT_DIR = './output'
HANDBRAKE_PATH = 'HandBrakeCLI' # Cambia con il percorso completo se necessario
EXIFTOOL_PATH = 'exiftool'

# Estensioni video comuni da cercare
VIDEO_EXTENSIONS = ('.mp4', '.mkv', '.avi', '.mov', '.wmv', '3gp')


def get_timezone_offset(date_str, time_str):
    """Calcola l'offset corretto (+01:00 o +02:00) per l'Italia in base alla data"""
    # Crea un oggetto datetime ingenuo
    naive_dt = datetime.strptime(f"{date_str}_{time_str}", "%Y%m%d_%H%M%S")
    
    # Definisce il fuso orario italiano
    italy_tz = pytz.timezone("Europe/Rome")
    
    # Localizza la data (pytz gestisce automaticamente DST/ora legale)
    localized_dt = italy_tz.localize(naive_dt)
    
    # Restituisce l'offset nel formato +HH:MM
    return localized_dt.strftime('%z')[:3] + ":" + localized_dt.strftime('%z')[3:]


def set_metadata(folder_path, filename):
    full_path = folder_path
    
    if not os.path.exists(full_path):
        print(f"   ! Errore: File non trovato {full_path}")
        return

    match = re.search(r'(\d{8})_(\d{6})', filename)
    if match:
        date_part, time_part = match.groups()
        
        # Calcola l'offset automatico (es. +01:00 o +02:00)
        try:
            offset = get_timezone_offset(date_part, time_part)
        except Exception:
            offset = "+01:00" # Fallback standard
            
        # Formato ISO richiesto da molti lettori: YYYY:MM:DD HH:MM:SS+HH:MM
        formatted_date = f"{date_part[:4]}:{date_part[4:6]}:{date_part[6:8]} {time_part[:2]}:{time_part[2:4]}:{time_part[4:6]}{offset}"
        
        print(f"   - Data rilevata: {formatted_date} (Offset: {offset})")
        
        cmd = [
            EXIFTOOL_PATH,
            '-overwrite_original',
            f'-AllDates={formatted_date}',
            f'-QuickTime:CreateDate={formatted_date}',
            f'-QuickTime:ModifyDate={formatted_date}',
            f'-QuickTime:TrackCreateDate={formatted_date}',
            f'-QuickTime:MediaCreateDate={formatted_date}',
            # Keys:CreationDate è fondamentale per l'app Foto di Apple e Google Foto
            f'-Keys:CreationDate={formatted_date}',
            full_path
        ]
        
        try:
            # shell=True necessario su Windows per alcuni percorsi
            subprocess.run(cmd, capture_output=True, text=True, check=True, shell=True)
            print(f"   √ Metadati aggiornati correttamente.")
        except subprocess.CalledProcessError as e:
            print(f"   ! Errore ExifTool: {e.stderr}")
    else:
        print(f"   ! Nome file non conforme (YYYYMMDD_HHMMSS): {filename}")


def convert_videos():
    # Crea la cartella di output se non esiste
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    for filename in os.listdir(INPUT_DIR):
        if filename.lower().endswith(VIDEO_EXTENSIONS):
            input_path = os.path.join(INPUT_DIR, filename)
            
            # Cambiamo l'estensione in .mkv o .mp4 per l'output
            base_name = os.path.splitext(filename)[0]
            output_path = os.path.join(OUTPUT_DIR, f"{base_name}.MP4")

            print(f"\n>>> Elaborazione di: {filename}")

            command = [
                HANDBRAKE_PATH,
                '-i', input_path,
                '-o', output_path,
                '-f', 'mp4',
                '-e', 'nvenc_h265',
                '--encoder-preset', 'medium',
                '-q', '30',              # Per NVENC, un valore tra 22 e 28 è ideale
                '--vfr',              # Permette il Variable Frame Rate (fondamentale per sorgenti da smartphone o web)
                '--crop-mode', 'auto',
                '--color-range', 'limited',
                '--encopts', 'rc-lookahead=10:spatial-aq=1:aq-strength=1',
                '--all-audio',
                '--all-subtitles'
            ]

            try:
                subprocess.run(command, check=True)

                set_metadata(output_path, filename)

                print(f"√ Completato: {output_path}")
            except subprocess.CalledProcessError as e:
                print(f"X Errore durante la conversione di {filename}: {e}")

if __name__ == "__main__":
    convert_videos()
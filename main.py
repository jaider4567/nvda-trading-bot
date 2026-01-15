import yfinance as yf
import pandas as pd
import numpy as np
import telebot
import os
from datetime import datetime

# Configuración segura de Telegram (usa variables de entorno)
TOKEN = os.getenv('TELEGRAM_TOKEN', '8504552150:AAFzo_lk3gFdcs7xH-YCGP9f7WwrE2aa1og')
CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '1688852509')

# Estado global persistente (para Railway/Render usar archivo)
ESTADO_ARCHIVO = 'estado.txt'

def cargar_estado():
    try:
        with open(ESTADO_ARCHIVO, 'r') as f:
            return int(f.read().strip())
    except:
        return 0

def guardar_estado(estado):
    with open(ESTADO_ARCHIVO, 'w') as f:
        f.write(str(estado))

def send_telegram(mensaje):
    try:
        bot = telebot.TeleBot(TOKEN)
        bot.send_message(CHAT_ID, mensaje)
        print("✅ Mensaje enviado")
    except Exception as e:
        print(f"❌ Error Telegram: {e}")

def analyze_nvda():
    try:
        # Cargar estado anterior
        estado_anterior = cargar_estado()
        
        # Descargar datos NVDA
        nvda = yf.Ticker("NVDA")
        df = nvda.history(period="60d", interval="1h").reset_index()
        
        if df.empty:
            return
            
        # Detectar columna de tiempo
        time_col = 'Datetime' if 'Datetime' in df.columns else 'Date'
        df[time_col] = pd.to_datetime(df[time_col])
        
        # Limpiar columnas
        df.drop(columns=['Dividends', 'Stock Splits', 'Volume'], 
                inplace=True, errors='ignore')
        
        # Medias móviles
        df['MA10'] = df['Close'].rolling(window=10, min_periods=1).mean()
        df['MA50'] = df['Close'].rolling(window=50, min_periods=1).mean()
        
        # Señal actual (1=COMPRAR, 0=NO OPERAR)
        señal_actual = 1 if df['MA10'].iloc[-1] > df['MA50'].iloc[-1] else 0
        precio_actual = df['Close'].iloc[-1]
        
        # SOLO envía mensaje si hay CAMBIO de señal
        if señal_actual != estado_anterior:
            if señal_actual == 1:
                mensaje = f"🟢 COMPRAR NVDA\n💰 ${precio_actual:.2f}\n⏰ {datetime.now().strftime('%H:%M')}"
                send_telegram(mensaje)
            else:
                mensaje = f"🔴 VENDER NVDA\n💰 ${precio_actual:.2f}\n⏰ {datetime.now().strftime('%H:%M')}"
                send_telegram(mensaje)
            
            # Guardar nuevo estado
            guardar_estado(señal_actual)
            print(f"✅ Nueva señal: {'COMPRAR' if señal_actual else 'VENDER'}")
        else:
            print("ℹ️ Sin cambios - no se envía mensaje")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    analyze_nvda()

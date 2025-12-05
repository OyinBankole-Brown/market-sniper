import tkinter as tk
from tkinter import messagebox
import yfinance as yf
import threading
import time
import smtplib
import os
from dotenv import load_dotenv

# Load secrets
load_dotenv()

class MarketSniper:
    def __init__(self, root):
        self.root = root
        self.root.title("Market Sniper - SPY & NAS")
        self.root.geometry("400x520")
        self.root.configure(bg="#1e1e2e")

        self.is_running = False
        
        # --- STATE FLAGS ---
        self.spy_alert_sent = False
        self.nas_alert_sent = False
        
        # --- UI LAYOUT ---
        tk.Label(root, text="MARKET SNIPER", font=("Impact", 24), bg="#1e1e2e", fg="#a6e3a1").pack(pady=20)

        # SPY Section
        self.spy_frame = self.create_asset_frame("SPY (S&P 500)", "590.00")
        self.spy_frame.pack(pady=10)

        # NAS Section
        self.nas_frame = self.create_asset_frame("NAS (Nasdaq-100)", "500.00")
        self.nas_frame.pack(pady=10)

        # Controls
        self.toggle_btn = tk.Button(root, text="START TRACKING", font=("Arial", 14, "bold"), 
                                    bg="#89b4fa", fg="#1e1e2e", cursor="hand2", command=self.toggle_tracking)
        self.toggle_btn.pack(pady=30, ipadx=10, ipady=5)

        # Status Bar
        self.status_label = tk.Label(root, text="Status: Idle", font=("Consolas", 10), bg="#1e1e2e", fg="#6c7086")
        self.status_label.pack(side=tk.BOTTOM, pady=10)

    def create_asset_frame(self, name, default_target):
        frame = tk.Frame(self.root, bg="#313244", bd=2, relief="flat")
        
        tk.Label(frame, text=name, font=("Arial", 14, "bold"), bg="#313244", fg="#cdd6f4").grid(row=0, column=0, columnspan=2, pady=5)
        
        price_lbl = tk.Label(frame, text="---", font=("Consolas", 20, "bold"), bg="#313244", fg="#f9e2af")
        price_lbl.grid(row=1, column=0, columnspan=2, pady=5)
        
        tk.Label(frame, text="Alert Below: $", font=("Arial", 10), bg="#313244", fg="#cdd6f4").grid(row=2, column=0, pady=5, sticky="e")
        entry = tk.Entry(frame, width=8, font=("Arial", 12), justify="center", bg="#45475a", fg="white", insertbackground="white")
        entry.insert(0, default_target)
        entry.grid(row=2, column=1, pady=5, sticky="w", padx=5)

        if "SPY" in name:
            self.spy_price_lbl = price_lbl
            self.spy_entry = entry
        else:
            self.nas_price_lbl = price_lbl
            self.nas_entry = entry
            
        return frame

    def toggle_tracking(self):
        if not self.is_running:
            self.is_running = True
            
            # RESET FLAGS ON START
            self.spy_alert_sent = False
            self.nas_alert_sent = False
            
            self.toggle_btn.config(text="STOP TRACKING", bg="#f38ba8")
            self.status_label.config(text="Status: Scanning Markets...", fg="#a6e3a1")
            
            self.thread = threading.Thread(target=self.tracking_loop)
            self.thread.daemon = True 
            self.thread.start()
        else:
            self.is_running = False
            self.toggle_btn.config(text="START TRACKING", bg="#89b4fa")
            self.status_label.config(text="Status: Stopped", fg="#6c7086")

    def tracking_loop(self):
        while self.is_running:
            try:
                # 1. Fetch Data
                spy_price = self.get_price("SPY")
                nas_price = self.get_price("QQQ") 
                
                # 2. Update GUI
                self.spy_price_lbl.config(text=f"${spy_price:,.2f}")
                self.nas_price_lbl.config(text=f"${nas_price:,.2f}")

                # 3. Check Targets with "LATCH" Logic
                try:
                    spy_target = float(self.spy_entry.get())
                    nas_target = float(self.nas_entry.get())

                    # --- SPY LOGIC ---
                    if spy_price < spy_target:
                        if not self.spy_alert_sent: 
                            self.send_alert("SPY", spy_price)
                            self.spy_alert_sent = True 
                    else:
                        self.spy_alert_sent = False 

                    # --- NAS LOGIC ---
                    if nas_price < nas_target:
                        if not self.nas_alert_sent: 
                            self.send_alert("NAS", nas_price)
                            self.nas_alert_sent = True 
                    else:
                        self.nas_alert_sent = False 

                except ValueError:
                    print("Invalid target price entered")

                # Wait 10 seconds before next check
                for _ in range(10): 
                    if not self.is_running: break
                    time.sleep(1)

            except Exception as e:
                print(f"Error: {e}")
                self.status_label.config(text="Connection Error", fg="red")
                time.sleep(5)

    def get_price(self, ticker):
        stock = yf.Ticker(ticker)
        return stock.fast_info.last_price

    def send_alert(self, ticker, price):
        status_msg = f"ALERT SENT: {ticker} @ ${price:,.2f}"
        print(status_msg)
        self.status_label.config(text=status_msg, fg="#f38ba8")
        
        try:
            sender_email = os.getenv("EMAIL_ADDRESS")
            password = os.getenv("EMAIL_PASSWORD")
            
            if not sender_email or not password:
                return 

            msg = f"Subject: {ticker} PRICE ALERT\n\nThe price dropped to ${price:,.2f}."
            server = smtplib.SMTP("smtp.gmail.com", 587)
            server.starttls()
            server.login(sender_email, password)
            server.sendmail(sender_email, sender_email, msg)
            server.quit()
        except Exception as e:
            print(f"Email failed: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = MarketSniper(root)
    root.mainloop()
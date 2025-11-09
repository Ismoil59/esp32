from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import requests
import os
import json
from datetime import datetime
from pathlib import Path
import asyncio

# Telegram Bot sozlamalari
TELEGRAM_BOT_TOKEN = "8356703189:AAHhN_r1VWyv1U1izutLsv5xSJRpO4WGr58"  # Bot token
TELEGRAM_USER_ID = "6275573416"    # Foydalanuvchi ID
telegram_bot = Bot(token=TELEGRAM_BOT_TOKEN)

# CORS sozlamalari
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Fayllar uchun papkalar
IMAGES_DIR = Path("images")
IMAGES_DIR.mkdir(exist_ok=True)

METADATA_FILE = "images_metadata.json"

# Metadata faylini yuklash
def load_metadata():
    if os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

# Metadata faylini saqlash
def save_metadata(metadata):
    with open(METADATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

# Statistika yaratish
def get_statistics():
    metadata = load_metadata()
    if not metadata:
        return "📊 Statistika bo'sh"
    
    total_images = len(metadata)
    total_size = sum(img['size'] for img in metadata)
    
    now = datetime.now()
    last_24h = [img for img in metadata 
                if (now - datetime.fromisoformat(img['saved_at'])).total_seconds() < 86400]
    
    ip_stats = {}
    for img in metadata:
        ip = img['source_ip']
        ip_stats[ip] = ip_stats.get(ip, 0) + 1
    
    stats_text = f"""📊 Dron Statistika

📈 Umumiy ma'lumotlar:
• Jami rasmlar: {total_images}
• Jami hajm: {total_size / (1024*1024):.2f} MB
• Oxirgi 24 soat: {len(last_24h)} rasm

🌐 IP manbalar:
"""
    for ip, count in ip_stats.items():
        stats_text += f"• {ip}: {count} rasm\n"
    
    return stats_text


# Rasmni olish va saqlash
@app.post("/fetch-image")
async def fetch_image(data: dict):
    try:
        ip_address = data.get('ip_address', '192.168.137.208')
        image_url = f"http://{ip_address}/photo.jpg"
        
        print(f"Rasm olinmoqda: {image_url}")
        response = requests.get(image_url, timeout=5, stream=True)
        
        if response.status_code != 200:
            raise Exception(f"Rasm olishda xatolik: {response.status_code}")
        
        ext = '.jpg'
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"drone_image_{timestamp}{ext}"
        filepath = IMAGES_DIR / filename
        
        with open(filepath, 'wb') as f:
            f.write(response.content)
        
        metadata = load_metadata()
        metadata.append({
            'filename': filename,
            'saved_at': datetime.now().isoformat(),
            'size': os.path.getsize(filepath),
            'source_ip': ip_address
        })
        save_metadata(metadata)
        
        print(f"Rasm saqlandi: {filename}")
        
        return JSONResponse({
            "success": True,
            "message": f"Rasm muvaffaqiyatli saqlandi: {filename}",
            "filename": filename
        })
        
    except Exception as e:
        error_msg = str(e)
        print(f"Xatolik: {error_msg}")
        return JSONResponse({
            "success": False,
            "message": f"Xatolik: {error_msg}"
        }, status_code=500)

# Saqlangan rasmlarni ro'yxatini olish
@app.get("/list-images")
async def list_images():
    try:
        metadata = load_metadata()
        return JSONResponse({
            "success": True,
            "images": metadata
        })
    except Exception as e:
        return JSONResponse({
            "success": False,
            "message": f"Xatolik: {str(e)}"
        }, status_code=500)

# Barcha rasmlarni o'chirish
@app.delete("/clear-images")
async def clear_images():
    try:
        metadata = load_metadata()
        
        deleted_count = 0
        for img_data in metadata:
            filepath = IMAGES_DIR / img_data['filename']
            if filepath.exists():
                os.remove(filepath)
                deleted_count += 1
        
        save_metadata([])
        print(f"{deleted_count} ta rasm o'chirildi")
        
        return JSONResponse({
            "success": True,
            "message": f"{deleted_count} ta rasm muvaffaqiyatli o'chirildi",
            "deleted_count": deleted_count
        })
        
    except Exception as e:
        return JSONResponse({
            "success": False,
            "message": f"Xatolik: {str(e)}"
        }, status_code=500)


# Kompyuter hotspot qurilmalarini aniqlash
@app.get("/detect-hotspot")
async def detect_hotspot():
    try:
        import subprocess
        import re
        import socket
        
        hotspot_ips = []
        print("Kompyuter hotspot qurilmalari ARP jadvali orqali aniqlanmoqda...")
        
        try:
            result = subprocess.run(["arp", "-a"], capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                lines = result.stdout.splitlines()
                hotspot_devices = []
                
                for line in lines:
                    match = re.search(r"(\d+\.\d+\.\d+\.\d+)\s+([a-fA-F0-9\-:]+)", line)
                    if match:
                        ip, mac = match.groups()
                        if ip.startswith("192.168.137.") and ip != "192.168.137.1":
                            device = {
                                "ip": ip,
                                "mac": mac,
                                "type": "hotspot_device",
                                "status": "connected"
                            }
                            hotspot_devices.append(device)
                            print(f"Hotspot qurilmasi topildi (ARP): {ip} - {mac}")
                
                hotspot_ips.extend(hotspot_devices)
                
                # Agar ARP bo'sh bo'lsa yoki kam bo'lsa, ping sweep + HTTP tekshiruv
                if len(hotspot_devices) == 0:
                    print("ARP jadvalida qurilmalar topilmadi, diapazon pingi sinab ko‘rilmoqda (192.168.137.2-50)...")
                    for i in range(2, 51):
                        ip = f"192.168.137.{i}"
                        try:
                            ping_res = subprocess.run(["ping", "-n", "1", "-w", "300", ip], capture_output=True, text=True, timeout=2)
                        except Exception:
                            continue
                        if ping_res.returncode == 0:
                                status = "reachable"
                                # HTTP orqali tasdiqlashga harakat qilamiz
                                try:
                                    http_res = requests.get(f"http://{ip}/photo.jpg", timeout=0.8)
                                    if http_res.status_code == 200:
                                        status = "active"
                                except Exception:
                                    pass
                                hotspot_ips.append({
                                    "ip": ip,
                                    "type": "hotspot_device",
                                    "status": status
                                })
                                print(f"Ping orqali qurilma topildi: {ip} (status: {status})")
        except Exception as e:
            print(f"ARP buyrug‘i xatolik: {e}")
        
        if not hotspot_ips:
            hotspot_ips.append({
                "ip": "192.168.137.1",
                "type": "default_hotspot",
                "status": "suggested"
            })
            print("Standart hotspot IP qo‘shildi: 192.168.137.1")
        
        recommended_ip = "192.168.137.1"
        # Avval active, keyin connected/reachable, keyin birinchi element
        for device in hotspot_ips:
            if device.get("status") == "active":
                recommended_ip = device["ip"]
                break
        if recommended_ip == "192.168.137.1":
            for device in hotspot_ips:
                if device.get("status") in ("connected", "reachable"):
                    recommended_ip = device["ip"]
                    break
        
        return JSONResponse({
            "success": True,
            "hotspot_devices": hotspot_ips,
            "recommended_hotspot_ip": recommended_ip
        })
        
    except Exception as e:
        print(f"Hotspot aniqlashda xatolik: {e}")
        return JSONResponse({
            "success": False,
            "message": f"Xatolik: {str(e)}"
        }, status_code=500)

# IP manzilni aniqlash endpoint
@app.get("/detect-ip")
async def detect_ip():
    try:
        import socket
        import subprocess
        
        methods = []
        
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            methods.append({
                "method": "socket",
                "ip": local_ip
            })
        except:
            pass
        
        try:
            result = subprocess.run(['ipconfig'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'IPv4' in line and '192.168.' in line:
                        ip = line.split(':')[-1].strip()
                        methods.append({
                            "method": "ipconfig",
                            "ip": ip
                        })
                        break
        except:
            pass
        
        common_ips = [
            "192.168.43.1", "192.168.4.1", "192.168.137.1",
            "192.168.1.1", "192.168.0.1"
        ]
        
        for ip in common_ips:
            try:
                response = requests.get(f"http://{ip}/photo.jpg", timeout=2)
                if response.status_code == 200:
                    methods.append({
                        "method": "test_connection",
                        "ip": ip,
                        "status": "active"
                    })
            except:
                pass
        
        recommended_ip = None
        if methods:
            for method in methods:
                if method.get("status") == "active":
                    recommended_ip = method["ip"]
                    break
            if not recommended_ip:
                recommended_ip = methods[0]["ip"]
        
        return JSONResponse({
            "success": True,
            "detected_ips": methods,
            "recommended_ip": recommended_ip
        })
        
    except Exception as e:
        return JSONResponse({
            "success": False,
            "message": f"IP aniqlashda xatolik: {str(e)}"
        }, status_code=500)

# Rasmlarni statik fayl sifatida xizmat qilish
app.mount("/images", StaticFiles(directory="images"), name="images")

if __name__ == "__main__":
    import uvicorn
    print("Python server ishga tushmoqda...")
    print("Server manzili: http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)

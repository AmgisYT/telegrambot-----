import aiohttp
import config
import json
from datetime import datetime

class CryptoBotAPI:
    def __init__(self):
        self.token = config.CRYPTO_BOT_TOKEN
        self.base_url = "https://pay.crypt.bot/api"  # Основной API, не testnet
        
    async def create_invoice(self, amount, currency="USDT", description="Подписка на бота", payload=None):
        """Создает инвойс для оплаты"""
        url = f"{self.base_url}/createInvoice"
        
        # Исправленный формат данных согласно документации Crypto Bot API
        data = {
            "currency_type": "fiat",  # Используем fiat для USD
            "fiat": "USD",  # Фиатная валюта
            "amount": str(amount),
            "description": description,
            "payload": payload or "",
            "expires_in": 3600,  # Срок действия инвойса - 1 час
            "paid_btn_name": "viewItem",  # Другой тип кнопки
            "paid_btn_url": "https://t.me/your_bot_username",  # URL для кнопки после оплаты
        }
        
        headers = {
            "Crypto-Pay-API-Token": self.token,
            "Content-Type": "application/json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, headers=headers) as response:
                    response_text = await response.text()
                    print(f"Crypto Bot API Response: {response.status} - {response_text}")
                    
                    if response.status == 200:
                        result = await response.json()
                        if result.get("ok"):
                            return result["result"]
                        else:
                            print(f"Crypto Bot API Error: {result}")
                    else:
                        print(f"HTTP Error: {response.status} - {response_text}")
                    return None
        except Exception as e:
            print(f"Ошибка создания инвойса: {e}")
            return None
    
    async def get_invoice(self, invoice_id):
        """Получает информацию об инвойсе"""
        url = f"{self.base_url}/getInvoices"
        
        # Исправленный формат - invoice_ids должен быть в виде списка
        data = {
            "invoice_ids": [str(invoice_id)]
        }
        
        headers = {
            "Crypto-Pay-API-Token": self.token,
            "Content-Type": "application/json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, headers=headers) as response:
                    response_text = await response.text()
                    print(f"Get Invoice Response: {response.status} - {response_text}")
                    
                    if response.status == 200:
                        result = await response.json()
                        if result.get("ok") and result["result"]["items"]:
                            return result["result"]["items"][0]
                        else:
                            print(f"No invoice found or API error: {result}")
                    else:
                        print(f"HTTP Error: {response.status} - {response_text}")
                    return None
        except Exception as e:
            print(f"Ошибка получения инвойса: {e}")
            return None
    
    async def check_payment(self, invoice_id):
        """Проверяет статус оплаты инвойса"""
        invoice_data = await self.get_invoice(invoice_id)
        if invoice_data:
            return invoice_data.get("status") == "paid"
        return False

# Создаем экземпляр API
crypto_api = CryptoBotAPI()
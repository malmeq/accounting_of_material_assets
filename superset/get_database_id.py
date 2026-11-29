import requests
import json

def get_database_info():
    """Получение информации о базах данных в Superset"""
    
    BASE_URL = "http://localhost:8088"
    USERNAME = "admin"
    PASSWORD = "admin"
    
    session = requests.Session()
    
    login_data = {
        "username": USERNAME,
        "password": PASSWORD,
        "provider": "db"
    }
    
    response = session.post(f"{BASE_URL}/api/v1/security/login", json=login_data)
    if response.status_code != 200:
        print(f"Ошибка аутентификации: {response.text}")
        return
    
    access_token = response.json()['access_token']
    print("Успешная аутентификация")
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    db_response = session.get(f"{BASE_URL}/api/v1/database/", headers=headers)
    
    if db_response.status_code == 200:
        databases = db_response.json().get("result", [])
        print("\nНайденные базы данных:")
        print("-" * 50)
        for db in databases:
            print(f"ID: {db['id']} | Name: {db['database_name']} | Type: {db['backend']}")
            if 'sqlalchemy_uri' in db:
                uri = db['sqlalchemy_uri']
                if '@' in uri:
                    parts = uri.split('@')
                    auth_part = parts[0]
                    if ':' in auth_part:
                        protocol, credentials = auth_part.split('://')
                        username, password = credentials.split(':')
                        masked_uri = f"{protocol}://{username}:*****@{parts[1]}"
                        print(f"   Connection: {masked_uri}")
                    else:
                        print(f"   Connection: {uri}")
                else:
                    print(f"   Connection: {uri}")
            else:
                print(f"   Connection: Not available")
            print()
    else:
        print(f" Ошибка получения списка БД: {db_response.text}")

if __name__ == "__main__":
    get_database_info()
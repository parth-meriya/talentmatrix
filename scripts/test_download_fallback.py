import requests

url = "http://127.0.0.1:8000/api/v1/workflows/download-file?path=/static/resumes/e2278098f3d24c76b4cf78eb219a73bf_Nandani%20Makadiya%20(2)%20(1).pdf"
response = requests.get(url)

print("STATUS CODE:", response.status_code)
print("CONTENT TYPE:", response.headers.get("Content-Type"))
print("CONTENT LENGTH:", len(response.content))
if response.status_code == 200:
    print("SUCCESS! Downloaded PDF bytes successfully.")
else:
    print("RESPONSE TEXT:", response.text)

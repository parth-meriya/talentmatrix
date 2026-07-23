import httpx
import os
import uuid
from app.core.config import settings

class StorageAdapter:
    def __init__(self):
        self.supabase_url = settings.SUPABASE_URL
        self.supabase_key = settings.SUPABASE_KEY

    def upload_file(self, file_content: bytes, file_name: str, file_ext: str) -> str:
        """
        Uploads resume files to Supabase Storage bucket 'resumes' when credentials are configured.
        Otherwise, falls back to saving files inside the local static downloads directory.
        """
        if self.supabase_url and self.supabase_key and "supabase.co" in str(self.supabase_url):
            try:
                bucket_name = "resumes"
                unique_name = f"{uuid.uuid4().hex}_{file_name}"
                upload_url = f"{self.supabase_url}/storage/v1/object/{bucket_name}/{unique_name}"
                
                headers = {
                    "Authorization": f"Bearer {self.supabase_key}",
                    "apikey": self.supabase_key,
                    "Content-Type": "application/pdf" if file_ext == "pdf" else "application/octet-stream"
                }
                
                with httpx.Client(timeout=5.0) as client:
                    response = client.post(upload_url, headers=headers, content=file_content)
                    
                if response.status_code == 200:
                    return f"{self.supabase_url}/storage/v1/object/public/{bucket_name}/{unique_name}"
                else:
                    print(f"Supabase upload status: {response.status_code}")
            except Exception as e:
                print(f"Supabase storage upload skipped/failed: {e}")

        # Local static directory fallback
        os.makedirs("static/resumes", exist_ok=True)
        os.makedirs("backend/static/resumes", exist_ok=True)
        unique_name = f"{uuid.uuid4().hex}_{file_name}"
        
        filepath1 = os.path.join("static", "resumes", unique_name)
        with open(filepath1, "wb") as f:
            f.write(file_content)

        if os.path.exists("backend/static/resumes"):
            filepath2 = os.path.join("backend", "static", "resumes", unique_name)
            with open(filepath2, "wb") as f:
                f.write(file_content)

        return f"/static/resumes/{unique_name}"

storage_adapter = StorageAdapter()

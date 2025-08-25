import os
import re
from datetime import datetime
from flask import current_app
from models import Course, Certificate, db

def cleanup_orphaned_files():
    """Veritabanında olmayan dosyaları temizle"""
    upload_folder = current_app.config['UPLOAD_FOLDER']
    if not os.path.exists(upload_folder):
        return [], []
    
    # Veritabanındaki dosyaları topla
    used_files = set()
    
    # Kurs dosyaları
    courses = Course.query.all()
    for course in courses:
        # Video dosyaları
        for video in course.videos:
            if video.video_path:
                used_files.add(video.video_path)
        
        # PDF dosyaları
        for pdf in course.pdfs:
            if pdf.pdf_path:
                used_files.add(pdf.pdf_path)
        
        # Test dosyaları
        if course.test_pdf:
            used_files.add(course.test_pdf)
        if course.test_images:
            used_files.add(course.test_images)
    
    # Sertifika dosyaları
    certificates = Certificate.query.all()
    for cert in certificates:
        if cert.certificate_path:
            used_files.add(cert.certificate_path)
    
    # Uploads klasöründeki tüm dosyaları kontrol et
    orphaned_files = []
    protected_files = []
    total_size = 0
    
    for filename in os.listdir(upload_folder):
        file_path = os.path.join(upload_folder, filename)
        if os.path.isfile(file_path):
            file_size = os.path.getsize(file_path)
            
            # Rapor dosyalarını koru
            if filename.startswith('multi_report_') and filename.endswith('.xlsx'):
                protected_files.append({
                    'name': filename,
                    'size': file_size,
                    'reason': 'Rapor dosyası'
                })
                continue
            
            if filename not in used_files:
                orphaned_files.append({
                    'name': filename,
                    'path': file_path,
                    'size': file_size,
                    'created': datetime.fromtimestamp(os.path.getctime(file_path))
                })
                total_size += file_size
    
    return orphaned_files, protected_files, total_size

def delete_orphaned_files(confirm=False):
    """Yetim dosyaları sil"""
    if not confirm:
        raise ValueError("Silme işlemi için confirm=True gerekli")
    
    orphaned_files, _, total_size = cleanup_orphaned_files()
    deleted_files = []
    errors = []
    
    for file_info in orphaned_files:
        try:
            os.remove(file_info['path'])
            deleted_files.append(file_info['name'])
        except Exception as e:
            errors.append(f"{file_info['name']}: {str(e)}")
    
    return deleted_files, errors, total_size

def get_upload_folder_info():
    """Upload klasörü hakkında bilgi al"""
    upload_folder = current_app.config['UPLOAD_FOLDER']
    if not os.path.exists(upload_folder):
        return {
            'exists': False,
            'total_files': 0,
            'total_size': 0,
            'file_types': {}
        }
    
    total_files = 0
    total_size = 0
    file_types = {}
    
    for filename in os.listdir(upload_folder):
        file_path = os.path.join(upload_folder, filename)
        if os.path.isfile(file_path):
            total_files += 1
            file_size = os.path.getsize(file_path)
            total_size += file_size
            
            # Dosya tipini belirle
            if filename.startswith('video_'):
                file_type = 'Video'
            elif filename.startswith('pdf_'):
                file_type = 'PDF'
            elif filename.startswith('test_') or filename.startswith('testimg_'):
                file_type = 'Test'
            elif filename.startswith('auto_cert_'):
                file_type = 'Sertifika'
            elif filename.startswith('multi_report_'):
                file_type = 'Rapor'
            else:
                file_type = 'Diğer'
            
            if file_type not in file_types:
                file_types[file_type] = {'count': 0, 'size': 0}
            
            file_types[file_type]['count'] += 1
            file_types[file_type]['size'] += file_size
    
    return {
        'exists': True,
        'total_files': total_files,
        'total_size': total_size,
        'file_types': file_types
    }

def format_file_size(size_bytes):
    """Dosya boyutunu okunabilir formata çevir"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}" 
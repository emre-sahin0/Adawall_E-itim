#!/usr/bin/env python3
"""
Startup script for the new professional structure
"""

import os
from migrate_data import migrate_database
from app import create_app

def main():
    print("🚀 AdaWall Eğitim Platformu - Professional Edition")
    print("=" * 50)
    
    # Run migration - TEMPORARILY DISABLED
    # migrate_database()
    
    # Create app
    app = create_app()
    
    # Create database tables
    with app.app_context():
        from models.base import db
        from models import User, Course, Video, Pdf, Progress, PdfProgress
        
        print("🔧 Veritabanı tabloları oluşturuluyor...")
        try:
            db.create_all()
            print("✅ Tüm tablolar oluşturuldu")
            
            # Check if admin user exists
            from werkzeug.security import generate_password_hash
            admin = User.query.filter_by(username='admin').first()
            if not admin:
                print("👤 Admin kullanıcısı oluşturuluyor...")
                admin = User(
                    username='admin',
                    email='admin@example.com',
                    first_name='Admin',
                    last_name='User',
                    password_hash=generate_password_hash('admin123'),
                    is_admin=True
                )
                db.session.add(admin)
                db.session.commit()
                print("✅ Admin kullanıcısı oluşturuldu")
            else:
                print("✅ Admin kullanıcısı zaten mevcut")
                
        except Exception as e:
            print(f"❌ Veritabanı hatası: {e}")
            return
    
    print("\n🌟 Platform başlatılıyor...")
    print("📍 Admin Login: http://localhost:5000/auth/login")
    print("👤 Username: admin")
    print("🔑 Password: admin123")
    print("=" * 50)
    
    # Start the application
    app.run(host='0.0.0.0', port=5000, debug=False)

if __name__ == '__main__':
    main() 
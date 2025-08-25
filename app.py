from dotenv import load_dotenv
load_dotenv()
from flask import Flask, render_template, request, redirect, url_for
from flask_migrate import Migrate
from models.base import db, login_manager
from services.email_service import mail
from config import Config
from controllers.video_stream import video_stream_bp
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import current_user



def create_app():
    """Application Factory Pattern"""
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'login'
    mail.init_app(app)
    
    # Initialize migration
    migrate = Migrate(app, db)
    
    # Register Blueprints
    from controllers.auth import auth_bp
    from controllers.admin import admin_bp
    from controllers.course import course_bp
    from controllers.user import user_bp
    from controllers.api_auth import api_auth_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(course_bp, url_prefix='/course')
    app.register_blueprint(user_bp)
    app.register_blueprint(api_auth_bp)
    app.register_blueprint(video_stream_bp)
    
    # Rate Limiter
    limiter = Limiter(app=app, key_func=get_remote_address, default_limits=["100 per minute"])
    
    # Import all route functions
    from controllers.user import dashboard, profile, certificates, delete_account
    from controllers.auth import login, logout, register, forgot_password, reset_password_with_token
    from controllers.admin import (courses, users, groups, reports, new_course, announcements, 
                                 certificates as admin_certificates, certificate_operations, 
                                 user_certificates as admin_user_certificates, database, password_requests,
                                 approve_password_request, reject_password_request,
                                 delete_group, edit_group, download_multi_report, backup_database,
                                 export_database, import_database, reset_database, edit_user, delete_user, admin_dashboard, file_cleanup)
    from controllers.course import view_course, video, pdf_viewer, pdf_test, delete_course
    
    # Add old-style routes for template compatibility
    def index():
        if hasattr(current_user, 'is_authenticated') and current_user.is_authenticated and getattr(current_user, 'is_admin', False):
            return redirect(url_for('admin_dashboard'))
        return render_template('index.html')
    app.add_url_rule('/', 'index', index)
    def dashboard_router():
        if hasattr(current_user, 'is_authenticated') and current_user.is_authenticated and getattr(current_user, 'is_admin', False):
            return redirect(url_for('admin_dashboard'))
        return dashboard()
    app.add_url_rule('/dashboard', 'dashboard', dashboard_router, methods=['GET'])
    app.add_url_rule('/login', 'login', login, methods=['GET', 'POST'])
    app.add_url_rule('/logout', 'logout', logout)
    app.add_url_rule('/register', 'register', register, methods=['GET', 'POST'])
    app.add_url_rule('/forgot_password', 'forgot_password', forgot_password, methods=['GET', 'POST'])
    app.add_url_rule('/reset_password/<token>', 'reset_password_with_token', reset_password_with_token, methods=['GET', 'POST'])
    app.add_url_rule('/profile', 'profile', profile, methods=['GET', 'POST'])
    app.add_url_rule('/user_certificates', 'user_certificates', certificates)
    app.add_url_rule('/delete_account', 'delete_account', delete_account, methods=['POST'])
    
    # Admin routes
    app.add_url_rule('/admin_courses', 'admin_courses', courses)
    app.add_url_rule('/admin_users', 'admin_users', users)
    app.add_url_rule('/admin_groups', 'admin_groups', groups, methods=['GET', 'POST'])
    app.add_url_rule('/admin_reports', 'admin_reports', reports)
    
    # Direct new_course function
    def new_course_direct():
        """Direct new_course function for template compatibility"""
        from flask import request, render_template, flash, redirect, url_for
        from flask_login import current_user
        
        if request.method == 'POST':
            # Handle POST request - actually create the course
            try:
                from services.course_service import CourseService
                
                # Create course using CourseService
                new_course, error = CourseService.create_course(request.form, request.files)
                
                if error:
                    flash(f'Kurs oluşturulamadı: {error}', 'danger')
                else:
                    flash('Kurs başarıyla oluşturuldu!', 'success')
                    return redirect(url_for('admin_courses'))
                    
            except Exception as e:
                print(f"ERROR creating course: {e}")
                flash(f'Kurs oluşturulurken hata oluştu: {str(e)}', 'danger')
        
        # GET request - render template with categories
        try:
            # Import models inside the function to avoid circular imports
            from models.user import User, Group
            from models.category import Category
            
            # Query database
            users = User.query.filter_by(is_admin=False).all()
            groups = Group.query.all()
            categories = Category.query.all()
            
            print(f"DEBUG: Rendering new_course with {len(categories)} categories")
            for cat in categories:
                print(f"  - Category: {cat.name}")
            
            # Check if categories are actually loaded
            if not categories:
                print("WARNING: No categories found in database!")
                # Try to create categories if none exist
                create_categories_if_needed()
                categories = Category.query.all()
                print(f"After creation: {len(categories)} categories")
            
            return render_template('new_course.html', users=users, groups=groups, categories=categories)
            
        except Exception as e:
            print(f"ERROR in new_course_direct: {e}")
            import traceback
            traceback.print_exc()
            # Return empty lists if there's an error
            return render_template('new_course.html', users=[], groups=[], categories=[])
    
    def create_categories_if_needed():
        """Create categories if they don't exist"""
        try:
            from models.category import Category
            
            # Check if categories exist
            if Category.query.count() == 0:
                print("Creating default categories...")
                default_categories = [
                    "Genel Eğitim",
                    "Teknik Eğitim", 
                    "Güvenlik Eğitimi",
                    "İş Sağlığı ve Güvenliği",
                    "Yazılım Eğitimi",
                    "Donanım Eğitimi",
                    "Yönetim Eğitimi",
                    "Satış ve Pazarlama",
                    "Müşteri Hizmetleri",
                    "Diğer"
                ]
                
                for cat_name in default_categories:
                    category = Category(name=cat_name)
                    db.session.add(category)
                    print(f"  ➕ Kategori eklendi: {cat_name}")
                
                db.session.commit()
                print(f"✅ {len(default_categories)} kategori oluşturuldu!")
            else:
                print(f"Categories already exist: {Category.query.count()}")
                
        except Exception as e:
            print(f"Error creating categories: {e}")
            db.session.rollback()
    
    app.add_url_rule('/new_course', 'new_course', new_course_direct, methods=['GET', 'POST'])
    
    app.add_url_rule('/admin_announcements', 'admin_announcements', announcements, methods=['GET', 'POST'])
    app.add_url_rule('/admin_certificates', 'admin_certificates', admin_certificates)
    app.add_url_rule('/admin_certificate_operations', 'admin_certificate_operations', certificate_operations, methods=['GET', 'POST'])
    app.add_url_rule('/admin_user_certificates', 'admin_user_certificates', admin_user_certificates)
    app.add_url_rule('/admin_file_cleanup', 'admin_file_cleanup', file_cleanup, methods=['GET', 'POST'])
    app.add_url_rule('/admin_database', 'admin_database', database)
    app.add_url_rule('/admin_password_requests', 'admin_password_requests', password_requests)
    app.add_url_rule('/approve_password_request/<int:request_id>', 'approve_password_request', approve_password_request, methods=['POST'])
    app.add_url_rule('/reject_password_request/<int:request_id>', 'reject_password_request', reject_password_request, methods=['POST'])
    app.add_url_rule('/delete_group/<int:group_id>', 'delete_group', delete_group, methods=['POST'])
    app.add_url_rule('/edit_group/<int:group_id>', 'edit_group', edit_group, methods=['GET', 'POST'])
    app.add_url_rule('/edit_user/<int:user_id>', 'edit_user', edit_user, methods=['GET', 'POST'])
    app.add_url_rule('/delete_user/<int:user_id>', 'delete_user', delete_user, methods=['POST'])
    app.add_url_rule('/download_multi_report', 'download_multi_report', download_multi_report, methods=['POST'])
    app.add_url_rule('/backup_database', 'backup_database', backup_database, methods=['POST'])
    app.add_url_rule('/export_database', 'export_database', export_database, methods=['POST'])
    app.add_url_rule('/import_database', 'import_database', import_database, methods=['POST'])
    app.add_url_rule('/reset_database', 'reset_database', reset_database, methods=['POST'])
    
    # Course routes  
    app.add_url_rule('/course/<int:course_id>', 'course', view_course)
    app.add_url_rule('/video/<int:video_id>', 'video', video)
    app.add_url_rule('/pdf_viewer/<int:pdf_id>', 'pdf_viewer', pdf_viewer)
    app.add_url_rule('/pdf_test/<int:course_id>', 'pdf_test', pdf_test)
    app.add_url_rule('/delete_course/<int:course_id>', 'delete_course', delete_course, methods=['POST'])
    
    # Error handlers
    from utils.helpers import register_error_handlers
    register_error_handlers(app)
    
    # SQLite optimizations
    from utils.helpers import setup_sqlite_optimizations
    setup_sqlite_optimizations()
    
    return app 
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from voting_system.models import User, House, Student
from django.contrib.auth import get_user_model
User = get_user_model()

print("=" * 50)
print("🚀 Setting up initial data...")
print("=" * 50)

# 1. Create Houses
print("\n📋 Creating Houses...")
houses = [
    {'name': 'Red House', 'code': 'RED', 'color': '#FF0000', 'motto': 'Red for Courage'},
    {'name': 'Blue House', 'code': 'BLUE', 'color': '#0000FF', 'motto': 'Blue for Excellence'},
    {'name': 'Green House', 'code': 'GREEN', 'color': '#00FF00', 'motto': 'Green for Growth'},
    {'name': 'Yellow House', 'code': 'YELLOW', 'color': '#FFFF00', 'motto': 'Yellow for Wisdom'},
]

for h in houses:
    house, created = House.objects.get_or_create(
        name=h['name'],
        defaults={
            'code': h['code'],
            'color': h['color'],
            'motto': h['motto']
        }
    )
    if created:
        print(f"  ✅ Created: {house.name}")
    else:
        print(f"  ⚠️ Already exists: {house.name}")

# 2. Create Admin User
print("\n👤 Creating Admin User...")
admin_user, created = User.objects.get_or_create(
    username='admin',
    defaults={
        'email': 'admin@school.com',
        'role': 'super_admin',
        'is_staff': True,
        'is_superuser': True
    }
)
if created:
    admin_user.set_password('admin123')
    admin_user.save()
    print("  ✅ Admin user created: admin / admin123")
else:
    print("  ⚠️ Admin user already exists")

# 3. Create Sample Students
print("\n👨‍🎓 Creating Sample Students...")
red_house = House.objects.get(name='Red House')
blue_house = House.objects.get(name='Blue House')
green_house = House.objects.get(name='Green House')
yellow_house = House.objects.get(name='Yellow House')

students_data = [
    {
        'username': 'ram123',
        'password': 'student123',
        'full_name': 'Ram Sharma',
        'email': 'ram@example.com',
        'house': red_house,
        'student_class': 10,
        'section': 'A'
    },
    {
        'username': 'sita456',
        'password': 'student123',
        'full_name': 'Sita Patel',
        'email': 'sita@example.com',
        'house': blue_house,
        'student_class': 9,
        'section': 'B'
    },
    {
        'username': 'krishna789',
        'password': 'student123',
        'full_name': 'Krishna Koirala',
        'email': 'krishna@example.com',
        'house': red_house,
        'student_class': 10,
        'section': 'A'
    },
    {
        'username': 'gita001',
        'password': 'student123',
        'full_name': 'Gita Thapa',
        'email': 'gita@example.com',
        'house': green_house,
        'student_class': 8,
        'section': 'C'
    },
    {
        'username': 'hari002',
        'password': 'student123',
        'full_name': 'Hari Singh',
        'email': 'hari@example.com',
        'house': yellow_house,
        'student_class': 9,
        'section': 'B'
    }
]

created_count = 0
for data in students_data:
    # Create user
    user, created = User.objects.get_or_create(
        username=data['username'],
        defaults={
            'email': data['email'],
            'role': 'student'
        }
    )
    if created:
        user.set_password(data['password'])
        user.save()
        print(f"  ✅ Created user: {user.username}")
    
    # Create student profile
    student, created = Student.objects.get_or_create(
        user=user,
        defaults={
            'full_name': data['full_name'],
            'house': data['house'],
            'student_class': data['student_class'],
            'section': data['section'],
            'email': data['email'],
            'registration_number': f"REG-{data['username'].upper()}",
            'is_eligible_to_vote': True
        }
    )
    if created:
        student.generate_qr_code()
        student.save()
        created_count += 1
        print(f"  ✅ Created student: {student.full_name} (ID: {student.student_id})")
    else:
        print(f"  ⚠️ Student already exists: {student.full_name}")

print("\n" + "=" * 50)
print("🎉 SETUP COMPLETE!")
print("=" * 50)
print("\n📝 Login Credentials:")
print("  🔑 Admin:    admin / admin123")
print("  👨‍🎓 Student1: ram123 / student123")
print("  👨‍🎓 Student2: sita456 / student123")
print("  👨‍🎓 Student3: krishna789 / student123")
print("  👨‍🎓 Student4: gita001 / student123")
print("  👨‍🎓 Student5: hari002 / student123")
print("\n🔗 Admin Panel: http://localhost:8000/admin/")
print("🔗 API: http://localhost:8000/api/")
print("\n💡 Tip: Use 'python manage.py runserver' to start the server")
import json
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, BasePermission
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.db import transaction
from django.utils import timezone
from django.contrib.auth.models import Group
from .models import *
from .serializers import *
from .blockchain import get_blockchain_core


import csv
import io
import openpyxl  # For Excel files
from django.http import JsonResponse
from django.contrib.auth.hashers import make_password


from django.http import JsonResponse

def test_api(request):
    return JsonResponse({
        'message': 'API is working!', 
        'status': 'success',
        'version': '1.0'
    })



def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

# ========== CUSTOM PERMISSION CLASSES ==========
class IsAdminOrSuperAdmin(BasePermission):
    """
    Allows access only to super_admin and election_admin users.
    """
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role in ['super_admin', 'election_admin']
        )
    
    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)

class IsStudent(BasePermission):
    """
    Allows access only to student users.
    """
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role == 'student'
        )
    
    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)

class IsCandidate(BasePermission):
    """
    Allows access only to candidate users.
    """
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role == 'candidate'
        )

class IsSuperAdmin(BasePermission):
    """
    Allows access only to super_admin users.
    """
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role == 'super_admin'
        )

class IsElectionAdmin(BasePermission):
    """
    Allows access only to election_admin users.
    """
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role == 'election_admin'
        )

class StudentUploadViewSet(viewsets.GenericViewSet):
    permission_classes = [IsAdminOrSuperAdmin]
    
    @action(detail=False, methods=['post'])
    def upload_students(self, request):
        """
        Upload students from CSV or Excel file
        Expected columns: 
        - student_id, name, email, class, section, house, gender, dob
        """
        if 'file' not in request.FILES:
            return Response({'error': 'No file provided'}, status=status.HTTP_400_BAD_REQUEST)
        
        file = request.FILES['file']
        
        # Check file extension
        file_extension = file.name.split('.')[-1].lower()
        
        if file_extension not in ['csv', 'xlsx', 'xls']:
            return Response({'error': 'Unsupported file format. Use CSV or Excel'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            if file_extension == 'csv':
                data = self.parse_csv(file)
            else:
                data = self.parse_excel(file)
            
            return self.process_student_data(data, request)
            
        except Exception as e:
            return Response({'error': f'Error processing file: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)
    
    def parse_csv(self, file):
        """Parse CSV file"""
        data = []
        csv_file = io.TextIOWrapper(file, encoding='utf-8')
        reader = csv.DictReader(csv_file)
        
        for row in reader:
            data.append(row)
        return data
    
    def parse_excel(self, file):
        """Parse Excel file"""
        workbook = openpyxl.load_workbook(file)
        sheet = workbook.active
        
        # Get headers from first row
        headers = []
        for cell in sheet[1]:
            headers.append(cell.value)
        
        data = []
        for row in sheet.iter_rows(min_row=2, values_only=True):
            row_data = {}
            for i, value in enumerate(row):
                if i < len(headers):
                    row_data[headers[i]] = value
            data.append(row_data)
        
        return data
    
    @transaction.atomic
    def process_student_data(self, data, request):
        """Process and save student data"""
        successful = []
        failed = []
        
        for row in data:
            try:
                # Required fields
                student_id = row.get('student_id') or row.get('Student ID')
                name = row.get('name') or row.get('Name')
                email = row.get('email') or row.get('Email')
                student_class = row.get('class') or row.get('Class')
                section = row.get('section') or row.get('Section')
                house_name = row.get('house') or row.get('House')
                gender = row.get('gender') or row.get('Gender')
                dob = row.get('dob') or row.get('Date of Birth')
                
                if not all([student_id, name, email, student_class, section, house_name, gender]):
                    failed.append({
                        'row': row,
                        'error': 'Missing required fields'
                    })
                    continue
                
                # Get or create house
                house, _ = House.objects.get_or_create(
                    name=house_name,
                    defaults={'code': house_name[:3].upper()}
                )
                
                # Create user
                user = User.objects.create(
                    username=email,
                    email=email,
                    first_name=name.split(' ')[0] if name else '',
                    last_name=' '.join(name.split(' ')[1:]) if name else '',
                    role='student',
                    password=make_password(student_id)  # Default password = student_id
                )
                
                # Create student
                student = Student.objects.create(
                    user=user,
                    student_id=student_id,
                    full_name=name,
                    email=email,
                    student_class=int(student_class),
                    section=section.upper(),
                    house=house,
                    gender=gender.upper(),
                    date_of_birth=dob if dob else None,
                    is_eligible_to_vote=True if student_class >= '8' else False
                )
                
                # Generate QR code
                student.generate_qr_code()
                student.save()
                
                successful.append({
                    'student_id': student_id,
                    'name': name,
                    'house': house.name
                })
                
            except Exception as e:
                failed.append({
                    'row': row,
                    'error': str(e)
                })
        
        # Log the upload
        AuditLog.objects.create(
            user=request.user,
            action='upload_students',
            details={
                'successful': len(successful),
                'failed': len(failed)
            },
            ip_address=get_client_ip(request),
            device_info=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return Response({
            'message': f'Upload complete. {len(successful)} students added, {len(failed)} failed.',
            'successful': successful,
            'failed': failed,
            'total': len(data)
        })
    
    @action(detail=False, methods=['get'])
    def download_template(self, request):
        """Download a template CSV file"""
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="student_template.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'student_id', 'name', 'email', 'class', 'section', 'house', 'gender', 'dob'
        ])
        writer.writerow([
            'STU001', 'John Doe', 'john@example.com', '10', 'A', 'Red', 'M', '2008-01-01'
        ])
        writer.writerow([
            'STU002', 'Jane Smith', 'jane@example.com', '10', 'A', 'Red', 'F', '2008-02-15'
        ])
        
        return response



# # Permission classes (define if not in permissions.py)
# class IsAdminOrSuperAdmin:
#     def has_permission(self, request, view):
#         return request.user.is_authenticated and request.user.role in ['super_admin', 'election_admin']

# class IsStudent:
#     def has_permission(self, request, view):
#         return request.user.is_authenticated and request.user.role == 'student'

# def get_client_ip(request):
#     x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
#     if x_forwarded_for:
#         ip = x_forwarded_for.split(',')[0]
#     else:
#         ip = request.META.get('REMOTE_ADDR')
#     return ip

class AuthViewSet(viewsets.GenericViewSet):
    permission_classes = [AllowAny]
    
    @action(detail=False, methods=['post'])
    def login(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        print("=" * 50)
        print("🔑 LOGIN ATTEMPT")
        print(f"   Username: {username}")
        print(f"   Password: {password}")
        print("=" * 50)
        
        user = authenticate(username=username, password=password)
        
        print(f"   Authenticated: {user is not None}")
        if user:
            print(f"   User ID: {user.id}")
            print(f"   User Role: {user.role}")
            print(f"   Is active: {user.is_active}")
        else:
            # Check if user exists
            from django.contrib.auth import get_user_model
            User = get_user_model()
            user_exists = User.objects.filter(username=username).exists()
            print(f"   User exists in DB: {user_exists}")
            if user_exists:
                user_obj = User.objects.get(username=username)
                print(f"   Password check: {user_obj.check_password(password)}")
            # user = authenticate(username=username, password=password)
        if user:
            if not user.is_active:
                return Response({'error': 'Account is disabled'}, status=status.HTTP_403_FORBIDDEN)
            
            refresh = RefreshToken.for_user(user)
            
            # Create audit log
            AuditLog.objects.create(
                user=user,
                action='login',
                details={'method': 'password'},
                ip_address=get_client_ip(request),
                device_info=request.META.get('HTTP_USER_AGENT', '')
            )
            
            student_data = None
            if user.role == 'student' and hasattr(user, 'student_profile'):
                student_data = StudentSerializer(user.student_profile).data
            
            return Response({
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': UserSerializer(user).data,
                'student': student_data,
                'role': user.role
            })
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
    
    @action(detail=False, methods=['post'])
    def signup(self, request):
        return Response({'error': 'Signup is not allowed. Please contact admin.'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def logout(self, request):
        if request.user.is_authenticated:
            AuditLog.objects.create(
                user=request.user,
                action='logout',
                details={},
                ip_address=get_client_ip(request),
                device_info=request.META.get('HTTP_USER_AGENT', '')
            )
        return Response({'message': 'Logged out successfully'})
    
    # ========== ADD THIS INSIDE THE CLASS ==========
    @action(detail=False, methods=['post'])
    def change_password(self, request):
        """Change user password"""
        user = request.user
        
        # Check if user is authenticated
        if not user.is_authenticated:
            return Response(
                {'error': 'You must be logged in to change password'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        current_password = request.data.get('current_password')
        new_password = request.data.get('new_password')
        
        # Check current password
        if not user.check_password(current_password):
            return Response(
                {'error': 'Current password is incorrect'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate new password
        if len(new_password) < 6:
            return Response(
                {'error': 'Password must be at least 6 characters'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Change password
        user.set_password(new_password)
        user.save()
        # Log password change
        AuditLog.objects.create(
            user=user,
            action='change_password',
            details={'success': True},
            ip_address=get_client_ip(request),
            device_info=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return Response({'message': 'Password changed successfully'})
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def profile(self, request):
        """Get current user profile"""
        user = request.user
        data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role,
            'is_active': user.is_active,
        }
        
        if user.role == 'student' and hasattr(user, 'student_profile'):
            student = user.student_profile
            data['student'] = {
                'full_name': student.full_name,
                'student_id': student.student_id,
                'registration_number': student.registration_number,
                'house': student.house.name,
                'student_class': student.student_class,
                'section': student.section,
                'has_voted': student.has_voted,
                'is_eligible_to_vote': student.is_eligible_to_vote,
            }
        
        return Response(data)
    
class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        if self.action == 'me':
            self.permission_classes = [IsAuthenticated]
        elif self.action in ['create', 'update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAdminOrSuperAdmin]
        else:
            self.permission_classes = [IsAuthenticated]
        return super().get_permissions()
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        if request.user.role == 'student':
            student = request.user.student_profile
            return Response(StudentSerializer(student).data)
        return Response({'error': 'Not a student'}, status=403)
    
    @action(detail=False, methods=['post'])
    def change_password(self, request):
        student = request.user.student_profile
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')
        
        if not student.user.check_password(old_password):
            return Response({'error': 'Old password is incorrect'}, status=400)
        
        if len(new_password) < 6:
            return Response({'error': 'Password must be at least 6 characters'}, status=400)
        
        student.user.set_password(new_password)
        student.user.save()
        
        return Response({'message': 'Password changed successfully'})
    
    @action(detail=False, methods=['get'])
    def get_qr(self, request):
        """Get QR code for the current student"""
        if request.user.role == 'student':
            student = request.user.student_profile
            if student.qr_code:
                return Response({'qr_code_url': student.qr_code.url})
            return Response({'error': 'QR code not generated'}, status=404)
        return Response({'error': 'Not a student'}, status=403)

class CandidateViewSet(viewsets.ModelViewSet):
    queryset = Candidate.objects.all()
    serializer_class = CandidateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        if self.action == 'apply':
            self.permission_classes = [IsStudent]
        elif self.action in ['approve', 'reject']:
            self.permission_classes = [IsAdminOrSuperAdmin]
        else:
            self.permission_classes = [IsAuthenticated]
        return super().get_permissions()
    
    @action(detail=False, methods=['post'])
    @transaction.atomic
    def apply(self, request):
        """Student applies to become a candidate"""
        # Check if user is a student
        if not hasattr(request.user, 'student_profile'):
            return Response(
                {'error': 'Only students can apply'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        student = request.user.student_profile
        
        # Check if student is eligible (class 8-10)
        if student.student_class < 8 or student.student_class > 10:
            return Response(
                {'error': 'Only students from classes 8-10 can apply'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate data
        serializer = CandidateApplicationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        position = serializer.validated_data['position']
        house_id = serializer.validated_data.get('house_id')
        
        # ========== HOUSE VALIDATION ==========
        # For house positions, student must belong to that house
        if position in ['house_captain', 'vice_house_captain']:
            if not house_id:
                return Response(
                    {'error': 'House is required for house captain positions'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            try:
                house = House.objects.get(id=house_id)
            except House.DoesNotExist:
                return Response(
                    {'error': 'Invalid house selected'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Student must belong to this house
            if student.house.id != house.id:
                print(student.house.id, house.id)
                return Response(
                    {'error': f'You can only apply for {house.name} house if you are a member of {house.name} house'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check if there's already an approved candidate from same house for this position
            existing_approved = Candidate.objects.filter(
                position=position,
                house=house,
                status='approved'
            ).exists()
            if existing_approved:
                return Response(
                    {'error': f'A candidate for {position} already exists in {house.name} house'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            # For school positions, no house required
            house = None
        
        # ========== SCHOOL POSITION VALIDATION ==========
        if position in ['school_captain', 'school_vice_captain']:
            # Check if student already applied for this school position
            if Candidate.objects.filter(student=student, position=position).exists():
                return Response(
                    {'error': f'You have already applied for {position}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check if there's already an approved candidate for this school position
            existing_approved = Candidate.objects.filter(
                position=position,
                status='approved'
            ).exists()
            if existing_approved:
                return Response(
                    {'error': f'A candidate for {position} already exists'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Check if student already applied for this position
        if Candidate.objects.filter(student=student, position=position).exists():
            return Response(
                {'error': f'You have already applied for {position}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create candidate application
        candidate = Candidate.objects.create(
            student=student,
            position=position,
            house=house,  # None for school positions
            manifesto=serializer.validated_data['manifesto'],
            campaign_slogan=serializer.validated_data['campaign_slogan'],
            profile_photo=serializer.validated_data.get('profile_photo'),
            status='pending'
        )
        
        # Notify admins
        for admin in User.objects.filter(role__in=['super_admin', 'election_admin']):
            Notification.objects.create(
                user=admin,
                title='New Candidate Application',
                message=f'{student.full_name} applied for {candidate.get_position_display()}',
                notification_type='info'
            )
        
        return Response({
            'message': 'Application submitted successfully',
            'candidate': CandidateSerializer(candidate).data
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'])
    def available_positions(self, request):
        """Get available positions for the student to apply"""
        if not hasattr(request.user, 'student_profile'):
            return Response(
                {'error': 'Only students can view available positions'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        student = request.user.student_profile
        
        # Check if student can apply (class 8-10)
        if student.student_class < 8 or student.student_class > 10:
            return Response({
                'eligible': False,
                'message': 'Only students from classes 8-10 can apply'
            })
        
        print("=" * 50)
        print("📋 AVAILABLE POSITIONS")
        print(f"👤 Student: {student.full_name}")
        print(f"🏠 Student's House: {student.house.name}")
        print(f"🔑 Student's House ID: {student.house.id}")
        print("=" * 50)
        
        positions = []
        
        # ========== FIX: Only show positions for the student's house ==========
        # Get the student's house only, not all houses
        student_house = student.house
        
        print(f"🏠 Showing positions only for: {student_house.name}")
        
        # ========== HOUSE POSITIONS (only for student's house) ==========
        # House Captain
        has_applied_house_captain = Candidate.objects.filter(
            student=student,
            position='house_captain'
        ).exists()
        
        if not has_applied_house_captain:
            has_captain = Candidate.objects.filter(
                position='house_captain',
                house=student_house,
                status='approved'
            ).exists()
            
            positions.append({
                'value': 'house_captain',
                'label': f'House Captain - {student_house.name}',
                'description': f'Lead {student_house.name} house',
                'house_id': str(student_house.id),
                'house_name': student_house.name,
                'is_member': True,
                'is_available': not has_captain,
                'reason': 'Position already filled' if has_captain else 'Available'
            })
        
        # Vice House Captain
        has_applied_vice = Candidate.objects.filter(
            student=student,
            position='vice_house_captain'
        ).exists()
        
        if not has_applied_vice:
            has_vice_captain = Candidate.objects.filter(
                position='vice_house_captain',
                house=student_house,
                status='approved'
            ).exists()
            
            positions.append({
                'value': 'vice_house_captain',
                'label': f'Vice House Captain - {student_house.name}',
                'description': f'Support {student_house.name} house',
                'house_id': str(student_house.id),
                'house_name': student_house.name,
                'is_member': True,
                'is_available': not has_vice_captain,
                'reason': 'Position already filled' if has_vice_captain else 'Available'
            })
        
        # ========== SCHOOL POSITIONS ==========
        # School Captain
        has_applied_school_captain = Candidate.objects.filter(
            student=student,
            position='school_captain'
        ).exists()
        
        if not has_applied_school_captain:
            has_captain = Candidate.objects.filter(
                position='school_captain',
                status='approved'
            ).exists()
            
            positions.append({
                'value': 'school_captain',
                'label': 'School Captain',
                'description': 'Represent the entire school',
                'house_id': None,
                'house_name': None,
                'is_member': True,
                'is_available': not has_captain,
                'reason': 'Position already filled' if has_captain else 'Available'
            })
        
        # School Vice Captain
        has_applied_school_vice = Candidate.objects.filter(
            student=student,
            position='school_vice_captain'
        ).exists()
        
        if not has_applied_school_vice:
            has_vice = Candidate.objects.filter(
                position='school_vice_captain',
                status='approved'
            ).exists()
            
            positions.append({
                'value': 'school_vice_captain',
                'label': 'School Vice Captain',
                'description': 'Support the school captain',
                'house_id': None,
                'house_name': None,
                'is_member': True,
                'is_available': not has_vice,
                'reason': 'Position already filled' if has_vice else 'Available'
            })
        
        print(f"✅ Total positions returned: {len(positions)}")
        for p in positions:
            print(f"  - {p['label']}: available={p['is_available']}")
        print("=" * 50)
        
        return Response({
            'eligible': True,
            'student': {
                'name': student.full_name,
                'house': student.house.name,
                'class': student.student_class,
                'house_id': str(student.house.id)
            },
            'positions': positions
        })
        
    @action(detail=False, methods=['get'])
    def my_applications(self, request):
        """Get all applications for the current student"""
        if not hasattr(request.user, 'student_profile'):
            return Response(
                {'error': 'Only students can view their applications'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        student = request.user.student_profile
        applications = Candidate.objects.filter(student=student)
        serializer = CandidateSerializer(applications, many=True)
        return Response(serializer.data)

class ElectionViewSet(viewsets.ModelViewSet):
    queryset = Election.objects.all()
    serializer_class = ElectionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'start', 'lock', 'publish_results']:
            self.permission_classes = [IsAdminOrSuperAdmin]
        return super().get_permissions()
    
    def get_queryset(self):
        user = self.request.user
        if user.role in ['super_admin', 'election_admin']:
            return Election.objects.all()
        return Election.objects.filter(status__in=['active', 'result_published'])
    
    @action(detail=True, methods=['get'])
    def candidates(self, request, pk=None):
        """Get all approved candidates for an election"""
        election = self.get_object()
        candidates = election.candidates.filter(status='approved')
        serializer = CandidateSerializer(candidates, many=True)
        return Response(serializer.data)
        
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active elections for the current user"""
        now = timezone.now()
        
        # Get all active elections
        elections = Election.objects.filter(
            status='active',
            start_date__lte=now,
            end_date__gte=now
        )
        
        # If user is student, only show elections they are eligible for
        user = request.user
        if user.role == 'student' and hasattr(user, 'student_profile'):
            student = user.student_profile
            eligible_elections = []
            for election in elections:
                # Check if student is eligible based on class
                if student.student_class < election.min_class_requirement or student.student_class > election.max_class_requirement:
                    continue
                
                # Check house eligibility for house elections
                if election.election_type in ['house_captain', 'vice_house_captain']:
                    if election.house and election.house.id == student.house.id:
                        # Check if student already voted
                        has_voted = Vote.objects.filter(voter=student, election=election).exists()
                        if not has_voted:
                            eligible_elections.append(election)
                else:
                    # School-wide elections
                    has_voted = Vote.objects.filter(voter=student, election=election).exists()
                    if not has_voted:
                        eligible_elections.append(election)
            elections = eligible_elections
        
        serializer = ElectionSerializer(elections, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        election = self.get_object()
        
        # Check if election has candidates
        if election.candidates.count() == 0:
            return Response({'error': 'Cannot start election with no candidates'}, status=400)
        
        # Check if candidates are approved
        has_pending = election.candidates.filter(status='pending').exists()
        if has_pending:
            return Response({'error': 'All candidates must be approved before starting election'}, status=400)
        
        election.status = 'active'
        election.save()
        
        # Notify eligible students
        eligible_students = Student.objects.filter(
            student_class__gte=election.min_class_requirement,
            student_class__lte=election.max_class_requirement
        )
        if election.election_type in ['house_captain', 'vice_house_captain']:
            eligible_students = eligible_students.filter(house=election.house)
        
        for student in eligible_students:
            Notification.objects.create(
                user=student.user,
                title='Election Started',
                message=f'{election.title} has started! You can now vote.',
                notification_type='info'
            )
        
        AuditLog.objects.create(
            user=request.user,
            action='start_election',
            details={'election_id': election.id},
            ip_address=get_client_ip(request),
            device_info=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return Response({'message': 'Election started'})
    
    @action(detail=True, methods=['post'])
    def lock(self, request, pk=None):
        election = self.get_object()
        
        if election.status != 'active':
            return Response({'error': 'Election must be active to lock'}, status=400)
        
        election.status = 'locked'
        election.save()
        
        AuditLog.objects.create(
            user=request.user,
            action='lock_election',
            details={'election_id': election.id},
            ip_address=get_client_ip(request),
            device_info=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return Response({'message': 'Election locked'})
    
    @action(detail=True, methods=['post'])
    def publish_results(self, request, pk=None):
        election = self.get_object()
        
        if election.status != 'locked':
            return Response({'error': 'Election must be locked first'}, status=400)
        
        election.status = 'result_published'
        election.results_published_at = timezone.now()
        election.save()
        
        # Notify all students
        for student in Student.objects.all():
            Notification.objects.create(
                user=student.user,
                title='Results Published',
                message=f'Results for {election.title} are now available!',
                notification_type='success'
            )
        
        AuditLog.objects.create(
            user=request.user,
            action='publish_result',
            details={'election_id': election.id},
            ip_address=get_client_ip(request),
            device_info=request.META.get('HTTP_USER_AGENT', '')
        )
        
        # Calculate results
        results = []
        for candidate in election.candidates.all().order_by('-vote_count'):
            percentage = (candidate.vote_count / election.total_votes_cast * 100) if election.total_votes_cast > 0 else 0
            results.append({
                'candidate_id': candidate.id,
                'name': candidate.student.full_name,
                'votes': candidate.vote_count,
                'percentage': round(percentage, 2)
            })
        
        return Response({
            'message': 'Results published',
            'results': results
        })
    
    @action(detail=True, methods=['get'])
    def approved_candidates(self, request, pk=None):
        """Get all approved candidates for an election"""
        election = self.get_object()
    # Get candidates that are approved
        candidates = election.candidates.filter(status='approved')
        serializer = CandidateSerializer(candidates, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def add_candidate(self, request, pk=None):
        """Add a candidate to the election"""
        election = self.get_object()
        candidate_id = request.data.get('candidate_id')
        
        try:
            candidate = Candidate.objects.get(id=candidate_id, status='approved')
            if candidate.position != election.election_type:
                return Response(
                    {'error': 'Candidate position does not match election type'},
                    status=400
                )
            
            if election.election_type in ['house_captain', 'vice_house_captain']:
                if candidate.house != election.house:
                    return Response(
                        {'error': 'Candidate must belong to the same house'},
                        status=400
                    )
            
            election.candidates.add(candidate)
            return Response({'message': 'Candidate added to election'})
        except Candidate.DoesNotExist:
            return Response({'error': 'Candidate not found'}, status=404)
        
class VotingViewSet(viewsets.GenericViewSet):
    permission_classes = [IsStudent]
    
    @action(detail=False, methods=['post'])
    @transaction.atomic
    def cast_vote(self, request):
        """Cast a vote"""
        try:
            print("=" * 50)
            print("📋 CAST VOTE CALLED")
            print(f"👤 User: {request.user}")
            print(f"📤 Request data: {request.data}")
            print("=" * 50)
            
            # Check if user is authenticated
            if not request.user.is_authenticated:
                return Response(
                    {'error': 'You must be logged in to vote'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            # Check if user is a student
            if not hasattr(request.user, 'student_profile'):
                return Response(
                    {'error': 'Only students can vote'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            student = request.user.student_profile
            
            # Get data from request
            election_id = request.data.get('election_id')
            candidate_id = request.data.get('candidate_id')
            
            if not election_id or not candidate_id:
                return Response(
                    {'error': 'election_id and candidate_id are required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check if student already voted in this election
            if Vote.objects.filter(voter=student, election_id=election_id).exists():
                return Response(
                    {'error': 'You have already voted in this election'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get election
            try:
                election = Election.objects.get(id=election_id)
            except Election.DoesNotExist:
                return Response(
                    {'error': 'Election not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Get candidate
            try:
                candidate = Candidate.objects.get(id=candidate_id)
            except Candidate.DoesNotExist:
                return Response(
                    {'error': 'Candidate not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Check if election is active
            now = timezone.now()
            if election.status != 'active':
                return Response(
                    {'error': 'Election is not active'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not (election.start_date <= now <= election.end_date):
                return Response(
                    {'error': 'Election is not currently open for voting'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check if student is eligible to vote
            if not student.is_eligible_to_vote:
                return Response(
                    {'error': 'You are not eligible to vote'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check class eligibility
            if student.student_class < election.min_class_requirement or student.student_class > election.max_class_requirement:
                return Response(
                    {'error': f'Only students from class {election.min_class_requirement} to {election.max_class_requirement} can vote in this election'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check house eligibility for house elections
            if election.election_type in ['house_captain', 'vice_house_captain']:
                if election.house and student.house != election.house:
                    return Response(
                        {'error': f'You can only vote in elections for your house ({student.house.name})'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                if candidate.house and candidate.house != student.house:
                    return Response(
                        {'error': f'You can only vote for candidates from your house ({student.house.name})'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Create vote record
            vote = Vote.objects.create(
                voter=student,
                candidate=candidate,
                election=election,
                ip_address=get_client_ip(request),
                device_fingerprint=request.META.get('HTTP_USER_AGENT', '')
            )


            # Get blockchain instance
            blockchain = Blockchain.get_chain()
            core = get_blockchain_core()
            
            # Create encrypted vote data
            vote_data = {
                'vote_id': str(vote.id),
                'voter_id': str(student.id),
                'candidate_id': str(candidate.id),
                'election_id': str(election.id),
                'timestamp': timezone.now().isoformat()
            }
            
            # Add transaction to blockchain
            transaction = core.add_transaction(
                blockchain,
                voter_id=student.id,
                candidate_id=candidate.id,
                election_id=election.id,
                encrypted_vote=json.dumps(vote_data)
            )
            
            # Mine the block
            block = core.mine(blockchain)
            
            # Update candidate vote count
            candidate.vote_count += 1
            candidate.save()
            
            # Update election total votes
            election.total_votes_cast += 1
            election.save()
            
            # Update student voting status
            student.has_voted = True
            student.last_voted_at = timezone.now()
            student.save()
            
            # Create receipt
            receipt = VoteReceipt.objects.create(
                vote=vote,
                block_hash=hashlib.sha256(f"{vote.id}{election.id}{timezone.now()}".encode()).hexdigest(),
                transaction_hash=vote.vote_hash
            )
            
            print(f"✅ Vote cast by {student.full_name} for {candidate.student.full_name}")
            
            return Response({
                'success': True,
                'message': 'Vote cast successfully',
                'receipt': {
                    'receipt_id': receipt.receipt_id,
                    'transaction_hash': receipt.transaction_hash,
                    'block_hash': receipt.block_hash,
                }
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            print(f"❌ ERROR in cast_vote: {str(e)}")
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'An error occurred: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'])
    def eligible_elections(self, request):
        student = request.user.student_profile
        now = timezone.now()
        
        elections = Election.objects.filter(
            status='active',
            start_date__lte=now,
            end_date__gte=now
        )
        
        eligible = []
        for election in elections:
            if election.election_type in ['house_captain', 'vice_house_captain']:
                if student.house == election.house and not Vote.objects.filter(voter=student, election=election).exists():
                    eligible.append(election)
            elif not Vote.objects.filter(voter=student, election=election).exists():
                eligible.append(election)
        
        serializer = ElectionSerializer(eligible, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def my_receipts(self, request):
        """Get all receipts for the current user"""
        if not hasattr(request.user, 'student_profile'):
            return Response(
                {'error': 'Only students can view receipts'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        student = request.user.student_profile
        receipts = VoteReceipt.objects.filter(vote__voter=student)
        
        # Format the response with election and candidate info
        data = []
        for receipt in receipts:
            data.append({
                'id': str(receipt.id),
                'receipt_id': receipt.receipt_id,
                'transaction_hash': receipt.transaction_hash,
                'block_hash': receipt.block_hash,
                'created_at': receipt.created_at,
                'election_title': receipt.vote.election.title,
                'candidate_name': receipt.vote.candidate.student.full_name,
            })
        
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def check_vote_status(self, request):
        """Check if user has voted in an election"""
        election_id = request.query_params.get('election_id')
        
        if not election_id:
            return Response(
                {'error': 'election_id parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if user is a student
        if not hasattr(request.user, 'student_profile'):
            return Response(
                {'error': 'Only students can check vote status'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        student = request.user.student_profile
        
        # Check if the election exists
        try:
            election = Election.objects.get(id=election_id)
        except Election.DoesNotExist:
            return Response(
                {'error': 'Election not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if the student has voted in this election
        has_voted = Vote.objects.filter(voter=student, election=election).exists()
        
        return Response({
            'has_voted': has_voted,
            'election_id': str(election.id),
            'election_title': election.title
        })

class BlockchainViewSet(viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def explorer(self, request):
        blockchain = Blockchain.get_chain()
        blocks = Block.objects.all().order_by('-index')
        
        return Response({
            'chain_length': len(blockchain.blocks),
            'total_votes': blockchain.total_votes,
            'is_valid': blockchain.is_chain_valid(),
            'blocks': BlockSerializer(blocks, many=True).data,
            'pending_transactions': len(blockchain.pending_transactions)
        })
    
    @action(detail=False, methods=['get'])
    def verify(self, request):
        blockchain = Blockchain.get_chain()
        is_valid = blockchain.is_chain_valid()
        
        AuditLog.objects.create(
            user=request.user,
            action='verify_blockchain',
            details={'is_valid': is_valid},
            ip_address=get_client_ip(request),
            device_info=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return Response({
            'is_valid': is_valid,
            'message': 'Blockchain is valid' if is_valid else 'Blockchain integrity compromised'
        })
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        total_blocks = Block.objects.count()
        total_votes = Vote.objects.count()
        total_voters = Student.objects.filter(has_voted=True).count()
        
        return Response({
            'total_blocks': total_blocks,
            'total_transactions': total_votes,
            'total_voters': total_voters,
            'last_block': BlockSerializer(Block.objects.first()).data if total_blocks > 0 else None,
        })


class ResultsViewSet(viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def published(self, request):
        """Get all published election results"""
        elections = Election.objects.filter(status='result_published')
        results = []
        
        for election in elections:
            candidates_data = []
            total_votes = election.total_votes_cast
            
            for candidate in election.candidates.all().order_by('-vote_count'):
                percentage = (candidate.vote_count / total_votes * 100) if total_votes > 0 else 0
                candidates_data.append({
                    'candidate_id': str(candidate.id),
                    'name': candidate.student.full_name,
                    'position': candidate.get_position_display(),
                    'house': candidate.house.name if candidate.house else None,
                    'votes': candidate.vote_count,
                    'percentage': round(percentage, 2),
                    'photo': candidate.profile_photo.url if candidate.profile_photo else None,
                    'is_winner': candidate.vote_count == max([c.vote_count for c in election.candidates.all()]) if election.candidates.count() > 0 else False
                })
            
            # Determine winner
            winner = candidates_data[0] if candidates_data else None
            
            results.append({
                'election_id': str(election.id),
                'title': election.title,
                'election_type': election.get_election_type_display(),
                'house': election.house.name if election.house else None,
                'total_votes': total_votes,
                'total_candidates': election.candidates.count(),
                'winner': winner,
                'candidates': candidates_data,
                'published_at': election.results_published_at or election.updated_at,
                'status': election.status
            })
        
        return Response(results)
    
    @action(detail=True, methods=['get'])
    def election(self, request, pk=None):
        """Get results for a specific election"""
        try:
            election = Election.objects.get(id=pk)
        except Election.DoesNotExist:
            return Response({'error': 'Election not found'}, status=404)
        
        if election.status not in ['result_published', 'locked', 'archived']:
            return Response({'error': 'Results are not available for this election yet'}, status=400)
        
        candidates_data = []
        total_votes = election.total_votes_cast
        
        for candidate in election.candidates.all().order_by('-vote_count'):
            percentage = (candidate.vote_count / total_votes * 100) if total_votes > 0 else 0
            candidates_data.append({
                'candidate_id': str(candidate.id),
                'name': candidate.student.full_name,
                'position': candidate.get_position_display(),
                'house': candidate.house.name if candidate.house else None,
                'manifesto': candidate.manifesto,
                'slogan': candidate.campaign_slogan,
                'votes': candidate.vote_count,
                'percentage': round(percentage, 2),
                'photo': candidate.profile_photo.url if candidate.profile_photo else None,
                'is_winner': candidate.vote_count == max([c.vote_count for c in election.candidates.all()]) if election.candidates.count() > 0 else False
            })
        
        winner = candidates_data[0] if candidates_data else None
        
        return Response({
            'election_id': str(election.id),
            'title': election.title,
            'election_type': election.get_election_type_display(),
            'house': election.house.name if election.house else None,
            'total_votes': total_votes,
            'total_candidates': election.candidates.count(),
            'winner': winner,
            'candidates': candidates_data,
            'published_at': election.results_published_at or election.updated_at,
            'status': election.status,
            'start_date': election.start_date,
            'end_date': election.end_date
        })
    
    @action(detail=False, methods=['get'])
    def my_elections(self, request):
        """Get results for elections the student participated in"""
        if not hasattr(request.user, 'student_profile'):
            return Response({'error': 'Only students can view their results'}, status=403)
        
        student = request.user.student_profile
        
        # Get elections where this student voted
        votes = Vote.objects.filter(voter=student).select_related('election')
        election_ids = [vote.election.id for vote in votes]
        
        elections = Election.objects.filter(id__in=election_ids, status='result_published')
        results = []
        
        for election in elections:
            candidates_data = []
            total_votes = election.total_votes_cast
            
            for candidate in election.candidates.all().order_by('-vote_count'):
                percentage = (candidate.vote_count / total_votes * 100) if total_votes > 0 else 0
                candidates_data.append({
                    'candidate_id': str(candidate.id),
                    'name': candidate.student.full_name,
                    'votes': candidate.vote_count,
                    'percentage': round(percentage, 2),
                    'is_winner': candidate.vote_count == max([c.vote_count for c in election.candidates.all()]) if election.candidates.count() > 0 else False
                })
            
            # Check if student voted for winner
            student_vote = votes.filter(election=election).first()
            voted_for_winner = False
            if student_vote:
                winner_candidate = election.candidates.all().order_by('-vote_count').first()
                voted_for_winner = student_vote.candidate.id == winner_candidate.id if winner_candidate else False
            
            results.append({
                'election_id': str(election.id),
                'title': election.title,
                'election_type': election.get_election_type_display(),
                'total_votes': total_votes,
                'winner': candidates_data[0] if candidates_data else None,
                'voted_for_winner': voted_for_winner,
                'published_at': election.results_published_at or election.updated_at
            })
        
        return Response(results)

@action(detail=False, methods=['post'])
def change_password(self, request):
    """Change user password"""
    user = request.user
    current_password = request.data.get('current_password')
    new_password = request.data.get('new_password')
    
    # Check current password
    if not user.check_password(current_password):
        return Response(
            {'error': 'Current password is incorrect'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate new password
    if len(new_password) < 6:
        return Response(
            {'error': 'Password must be at least 6 characters'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Change password
    user.set_password(new_password)
    user.save()
    
    # Log password change
    AuditLog.objects.create(
        user=user,
        action='change_password',
        details={'success': True},
        ip_address=get_client_ip(request),
        device_info=request.META.get('HTTP_USER_AGENT', '')
    )
    
    return Response({'message': 'Password changed successfully'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_stats(request):
    """Get dashboard statistics for students"""
    user = request.user
    
    total_elections = Election.objects.count()
    active_elections = Election.objects.filter(status='active').count()
    total_candidates = Candidate.objects.filter(status='approved').count()
    
    has_voted = False
    if user.role == 'student' and hasattr(user, 'student_profile'):
        has_voted = user.student_profile.has_voted
    
    return Response({
        'total_elections': total_elections,
        'active_elections': active_elections,
        'total_candidates': total_candidates,
        'has_voted': has_voted,
    })

# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def active_elections(request):
#     """Get active elections for the current user"""
#     import logging
#     logger = logging.getLogger(__name__)
    
#     print("=" * 50)
#     print("📋 active_elections called!")
#     print(f"👤 User: {request.user}")
#     print(f"🔑 Authenticated: {request.user.is_authenticated}")
#     print("=" * 50)
    
#     try:
#         now = timezone.now()
#         print(f"📅 Current time: {now}")
        
#         # Get ALL elections first
#         all_elections = Election.objects.all()
#         print(f"📊 Total elections in DB: {all_elections.count()}")
#         for e in all_elections:
#             print(f"  - {e.title}: status={e.status}, start={e.start_date}, end={e.end_date}")
        
#         # Get active elections
#         elections = Election.objects.filter(
#             status='active',
#             start_date__lte=now,
#             end_date__gte=now
#         )
#         print(f"📊 Active elections found: {elections.count()}")
        
#         user = request.user
#         if user.role == 'student' and hasattr(user, 'student_profile'):
#             student = user.student_profile
#             print(f"👤 Student: {student.full_name}")
#             print(f"   Class: {student.student_class}")
#             print(f"   House: {student.house.name}")
            
#             eligible = []
#             for e in elections:
#                 print(f"\n🔍 Checking election: {e.title}")
#                 print(f"   Min class: {e.min_class_requirement}, Max class: {e.max_class_requirement}")
#                 print(f"   Student class: {student.student_class}")
                
#                 if student.student_class < e.min_class_requirement or student.student_class > e.max_class_requirement:
#                     print(f"   ❌ Class not eligible")
#                     continue
                
#                 if e.election_type in ['house_captain', 'vice_house_captain']:
#                     print(f"   🏠 House election: {e.election_type}")
#                     if e.house:
#                         print(f"   Election house: {e.house.name}, Student house: {student.house.name}")
#                         if e.house.id == student.house.id:
#                             has_voted = Vote.objects.filter(voter=student, election=e).exists()
#                             print(f"   Has voted: {has_voted}")
#                             if not has_voted:
#                                 eligible.append(e)
#                         else:
#                             print(f"   ❌ Student not in this house")
#                     else:
#                         print(f"   ❌ Election has no house assigned")
#                 else:
#                     print(f"   🏫 School-wide election")
#                     has_voted = Vote.objects.filter(voter=student, election=e).exists()
#                     print(f"   Has voted: {has_voted}")
#                     if not has_voted:
#                         eligible.append(e)
#             elections = eligible
#             print(f"\n✅ Eligible elections: {len(elections)}")
#         else:
#             print("👤 User is not a student, showing all active elections")
        
#         serializer = ElectionSerializer(elections, many=True)
#         print(f"📤 Returning {len(serializer.data)} elections")
#         print("=" * 50)
        
#         return Response(serializer.data)
        
#     except Exception as e:
#         print(f"❌ ERROR in active_elections: {str(e)}")
#         import traceback
#         traceback.print_exc()
#         return Response({'error': str(e)}, status=500)


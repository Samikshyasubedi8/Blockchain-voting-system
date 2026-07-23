from urllib import request
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django import forms
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.urls import path
from django.db import transaction
from django.utils import timezone
import csv
import io
from .models import User, House, Student, Candidate, Election, Block, Vote, VoteReceipt, Notification, AuditLog

class CSVImportForm(forms.Form):
    csv_file = forms.FileField(label='Select CSV file')
    
    class Meta:
        fields = '__all__'

# ========== CUSTOM USER ADMIN ==========
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'role', 'is_active', 'last_login']
    list_filter = ['role', 'is_active']
    search_fields = ['username', 'email']
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal Info', {'fields': ('email', 'profile_photo')}),
        ('Permissions', {'fields': ('role', 'is_active', 'is_staff', 'is_superuser')}),
        ('Security', {'fields': ('device_fingerprint',)}),
        ('Important dates', {'fields': ('last_login', 'created_at')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 'role'),
        }),
    )
    
    readonly_fields = ['created_at']

# ========== HOUSE ADMIN ==========
@admin.register(House)
class HouseAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'color', 'motto']
    search_fields = ['name', 'code']
    list_filter = ['name']

# ========== STUDENT ADMIN ==========
@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'student_id', 'registration_number', 'house', 'student_class', 'section', 'has_voted', 'is_eligible_to_vote']
    list_filter = ['house', 'student_class', 'section', 'has_voted', 'is_eligible_to_vote']
    search_fields = ['full_name', 'student_id', 'registration_number', 'email']
    readonly_fields = ['student_id', 'registration_number', 'created_at']
    actions = ['export_as_csv', 'make_eligible', 'make_ineligible', 'reset_voting_status']
    
    def changelist_view(self, request, extra_context=None):
        """Add custom button to the student list page"""
        extra_context = extra_context or {}
        extra_context['show_import_button'] = True
        return super().changelist_view(request, extra_context=extra_context)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('import-csv/', self.import_csv, name='import_csv'),
        ]
        return custom_urls + urls

    def import_csv(self, request):
        if request.method == 'POST':
            form = CSVImportForm(request.POST, request.FILES)
            if form.is_valid():
                csv_file = request.FILES['csv_file']
                try:
                    decoded_file = csv_file.read().decode('utf-8')
                    io_string = io.StringIO(decoded_file)
                    
                    lines = io_string.readlines()
                    if not lines:
                        raise ValueError("File is empty")
                    
                    is_header = any(word in lines[0].lower() for word in ['full_name', 'email', 'name'])
                    
                    if is_header:
                        csv_reader = csv.DictReader(lines)
                    else:
                        fieldnames = ['full_name', 'email', 'house', 'student_class', 'section', 
                                    'username', 'password', 'eligible_to_vote', 'registration_number']
                        csv_reader = csv.DictReader(lines, fieldnames=fieldnames)
                    
                    success_count = 0
                    errors = []
                    
                    for row in csv_reader:
                        try:
                            with transaction.atomic():
                                if not any(row.values()):
                                    continue
                                
                                full_name = row.get('full_name', '').strip()
                                email = row.get('email', '').strip()
                                house_name = row.get('house', '').strip()
                                student_class = row.get('student_class', '').strip()
                                section = row.get('section', 'A').strip().upper()
                                username = row.get('username', email.split('@')[0]).strip()
                                password = row.get('password', 'student123')
                                eligible_to_vote = row.get('eligible_to_vote', 'True').lower() == 'true'
                                registration_number = row.get('registration_number', f"REG-{username.upper()}").strip()
                                
                                if not full_name or not email or not house_name or not student_class:
                                    raise ValueError(f"Missing required fields")
                                
                                if User.objects.filter(username=username).exists():
                                    raise ValueError(f"Username '{username}' already exists")
                                
                                if User.objects.filter(email=email).exists():
                                    raise ValueError(f"Email '{email}' already exists")
                                
                                house, _ = House.objects.get_or_create(
                                    name=house_name,
                                    defaults={'code': house_name[:3].upper()}
                                )
                                
                                user = User.objects.create_user(
                                    username=username,
                                    email=email,
                                    password=password,
                                    first_name=full_name.split(' ')[0] if full_name else '',
                                    last_name=' '.join(full_name.split(' ')[1:]) if full_name else '',
                                    role='student'
                                )
                                
                                student = Student.objects.create(
                                    user=user,
                                    full_name=full_name,
                                    email=email,
                                    house=house,
                                    student_class=int(student_class),
                                    section=section,
                                    is_eligible_to_vote=eligible_to_vote,
                                    registration_number=registration_number,
                                )
                                
                                success_count += 1
                                
                        except Exception as e:
                            errors.append(f"Row: {str(e)}")
                    
                    if success_count > 0:
                        self.message_user(request, f"✅ Successfully imported {success_count} students.")
                    if errors:
                        for error in errors[:5]:
                            self.message_user(request, f"⚠️ {error}", level=messages.ERROR)
                    
                except Exception as e:
                    self.message_user(request, f"❌ Error: {str(e)}", level=messages.ERROR)
                return redirect('..')
        else:
            form = CSVImportForm()
        
        return render(request, 'admin/csv_import.html', {
            'form': form,
            'title': 'Import Students from CSV',
        })
    
    def export_as_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="students_export.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Student ID', 'Registration Number', 'Full Name', 'Email', 
            'House', 'Class', 'Section', 'Has Voted', 'Eligible to Vote'
        ])
        
        for student in queryset:
            writer.writerow([
                student.student_id,
                student.registration_number,
                student.full_name,
                student.email,
                student.house.name,
                student.student_class,
                student.section,
                'Yes' if student.has_voted else 'No',
                'Yes' if student.is_eligible_to_vote else 'No'
            ])
        
        self.message_user(request, f"Exported {queryset.count()} students to CSV")
        return response
    
    def make_eligible(self, request, queryset):
        updated = queryset.update(is_eligible_to_vote=True)
        self.message_user(request, f"{updated} students marked as eligible to vote.")
    make_eligible.short_description = "Make selected students eligible to vote"
    
    def make_ineligible(self, request, queryset):
        updated = queryset.update(is_eligible_to_vote=False)
        self.message_user(request, f"{updated} students marked as ineligible to vote.")
    make_ineligible.short_description = "Make selected students ineligible to vote"
    
    def reset_voting_status(self, request, queryset):
        updated = queryset.update(has_voted=False, last_voted_at=None)
        self.message_user(request, f"Voting status reset for {updated} students.")
    reset_voting_status.short_description = "Reset voting status for selected students"

# ========== CANDIDATE ADMIN (ONLY ONCE!) ==========
@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ['candidate_id', 'student', 'position', 'house', 'status', 'vote_count', 'created_at']
    list_filter = ['position', 'status', 'house', 'created_at']
    search_fields = ['candidate_id', 'student__full_name', 'student__student_id']
    readonly_fields = ['candidate_id', 'vote_count', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Candidate Information', {
            'fields': ('candidate_id', 'student', 'position', 'house', 'manifesto', 'campaign_slogan', 'profile_photo')
        }),
        ('Approval Status', {
            'fields': ('status', 'approved_by', 'approved_at', 'rejection_reason')
        }),
        ('Voting', {
            'fields': ('vote_count',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['approve_candidates', 'reject_candidates', 'export_as_csv']
    
    def approve_candidates(self, request, queryset):
        updated = queryset.filter(status='pending').update(
            status='approved',
            approved_by=request.user,
            approved_at=timezone.now()
        )
        self.message_user(request, f"✅ {updated} candidates approved successfully.")
    approve_candidates.short_description = "Approve selected candidates"
    
    def reject_candidates(self, request, queryset):
        updated = queryset.filter(status='pending').update(
            status='rejected',
            approved_by=request.user,
            approved_at=timezone.now(),
            rejection_reason="Rejected by admin"
        )
        self.message_user(request, f"❌ {updated} candidates rejected.")
    reject_candidates.short_description = "Reject selected candidates"
    
    def export_as_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="candidates_export.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Candidate ID', 'Student Name', 'Position', 'House', 'Status', 'Votes'])
        
        for candidate in queryset:
            writer.writerow([
                candidate.candidate_id,
                candidate.student.full_name,
                candidate.get_position_display(),
                candidate.house.name if candidate.house else 'N/A',
                candidate.get_status_display(),
                candidate.vote_count
            ])
        
        return response
    export_as_csv.short_description = "Export selected candidates to CSV"
    
    def get_actions(self, request):
        actions = super().get_actions(request)
        if request.user.role not in ['super_admin', 'election_admin']:
            actions.pop('approve_candidates', None)
            actions.pop('reject_candidates', None)
        return actions
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.role in ['super_admin', 'election_admin']:
            return qs
        if hasattr(request.user, 'student_profile'):
            return qs.filter(student=request.user.student_profile)
        return qs.none()
    
    def has_add_permission(self, request):
        return request.user.role in ['super_admin', 'election_admin']
    
    def has_change_permission(self, request, obj=None):
        return request.user.role in ['super_admin', 'election_admin']
    
    def has_delete_permission(self, request, obj=None):
        return request.user.role == 'super_admin'

# ========== ELECTION ADMIN ==========
@admin.register(Election)
class ElectionAdmin(admin.ModelAdmin):
    list_display = ['election_id', 'title', 'election_type', 'house', 'status', 'start_date', 'end_date', 'total_votes_cast']
    list_filter = ['election_type', 'status', 'house', 'start_date']
    search_fields = ['election_id', 'title']
    readonly_fields = ['election_id', 'total_votes_cast', 'created_at']
    filter_horizontal = ['candidates']
    actions = ['duplicate_election', 'export_results_as_csv', 'publish_results']
    
    def duplicate_election(self, request, queryset):
        for election in queryset:
            new_election = election
            new_election.pk = None
            new_election.election_id = None
            new_election.status = 'draft'
            new_election.total_votes_cast = 0
            new_election.title = f"{election.title} (Copy)"
            new_election.save()
            new_election.candidates.set(election.candidates.all())
        self.message_user(request, f"Duplicated {queryset.count()} elections.")
    duplicate_election.short_description = "Duplicate selected elections"
    
    def export_results_as_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="election_results.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Election', 'Type', 'Candidate', 'House', 'Votes', 'Percentage'])
        
        for election in queryset:
            total = election.total_votes_cast
            for candidate in election.candidates.all().order_by('-vote_count'):
                percentage = (candidate.vote_count / total * 100) if total > 0 else 0
                writer.writerow([
                    election.title,
                    election.get_election_type_display(),
                    candidate.student.full_name,
                    candidate.house.name if candidate.house else 'N/A',
                    candidate.vote_count,
                    f"{percentage:.1f}%"
                ])
        
        return response
    export_results_as_csv.short_description = "Export election results to CSV"
    def publish_results(self, request, queryset):
        """Publish results for selected elections"""
        for election in queryset:
            if election.status == 'locked':
                election.status = 'result_published'
                election.results_published_at = timezone.now()
                election.save()
        self.message_user(request, f"Published results for {queryset.count()} elections.")
    publish_results.short_description = "Publish results for selected elections"

# ========== BLOCKCHAIN ADMIN ==========
@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    list_display = ['index', 'timestamp', 'block_hash', 'proof', 'is_valid']
    list_filter = ['is_valid']
    search_fields = ['block_hash', 'previous_hash']
    readonly_fields = ['block_hash', 'timestamp', 'index']
    actions = ['validate_blockchain']
    
    def validate_blockchain(self, request, queryset):
        from .models import Blockchain
        blockchain = Blockchain.get_chain()
        is_valid = blockchain.is_chain_valid()
        self.message_user(
            request, 
            f"Blockchain is {'valid' if is_valid else 'invalid'}!",
            level=messages.SUCCESS if is_valid else messages.ERROR
        )
    validate_blockchain.short_description = "Validate blockchain"

# ========== VOTE ADMIN ==========
@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    # Only show vote hash and timestamp - hide voter/candidate
    list_display = ['vote_hash', 'created_at']
    list_filter = ['created_at']
    search_fields = ['vote_hash']
    readonly_fields = ['vote_hash', 'created_at']
    
    
    
    
    
    def get_readonly_fields(self, request, obj=None):
        # Make all fields read-only
        return [f.name for f in self.model._meta.fields]
    
    def has_change_permission(self, request, obj=None):
        # Prevent editing votes
        return False
    
    def has_delete_permission(self, request, obj=None):
        # Prevent deleting votes
        return False
    
    def has_add_permission(self, request):
        # Prevent adding votes manually
        return False
    
    # ========== HIDE VOTER AND CANDIDATE INFO ==========
    def get_queryset(self, request):
        # Only show vote hash and timestamp
        return super().get_queryset(request).only('vote_hash', 'created_at')
    
    # ========== REMOVE DETAIL VIEW ==========
    def get_list_display_links(self, request, list_display):
        # Prevent clicking on votes to see details
        return None

# ========== VOTE RECEIPT ADMIN ==========
@admin.register(VoteReceipt)
class VoteReceiptAdmin(admin.ModelAdmin):
    list_display = [ 'transaction_hash', 'created_at']
    search_fields = ['receipt_id', 'vote__vote_hash']
    readonly_fields = ['receipt_id', 'transaction_hash', 'block_hash', 'created_at']

# ========== NOTIFICATION ADMIN ==========
@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read']
    search_fields = ['title', 'message', 'user__username']
    readonly_fields = ['created_at']

# ========== AUDIT LOG ADMIN ==========
@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'action', 'ip_address', 'timestamp']
    list_filter = ['action', 'timestamp']
    search_fields = ['user__username', 'ip_address']
    readonly_fields = ['timestamp']
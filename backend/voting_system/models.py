import hashlib
import json
import time
import random
import uuid
from io import BytesIO
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.files import File
from django.utils import timezone
from django.conf import settings

class User(AbstractUser):
    ROLE_CHOICES = (
        ('super_admin', 'Super Admin'),
        ('election_admin', 'Election Admin'),
        ('student', 'Student'),
        ('candidate', 'Candidate'),
        ('observer', 'Observer'),
    )
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    firebase_uid = models.CharField(max_length=255, unique=True, null=True, blank=True)
    profile_photo = models.ImageField(upload_to='profiles/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    device_fingerprint = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.username} - {self.role}"

class House(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=50, unique=True)
    code = models.CharField(max_length=10, unique=True)
    color = models.CharField(max_length=20, default='#00ff00')
    motto = models.TextField(blank=True)
    
    def __str__(self):
        return self.name

class Student(models.Model):
    CLASS_CHOICES = [(i, f'Class {i}') for i in range(1, 13)]
    SECTION_CHOICES = [('A', 'A'), ('B', 'B'), ('C', 'C')]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    registration_number = models.CharField(max_length=20, unique=True, blank=True)
    student_id = models.CharField(max_length=20, unique=True, blank=True)
    full_name = models.CharField(max_length=100)
    house = models.ForeignKey(House, on_delete=models.CASCADE)
    student_class = models.IntegerField(choices=CLASS_CHOICES)
    section = models.CharField(max_length=1, choices=SECTION_CHOICES)
    email = models.EmailField(unique=True)
    # QR Code removed - no longer needed
    profile_photo = models.ImageField(upload_to='students/', null=True, blank=True)
    is_eligible_to_vote = models.BooleanField(default=True)
    has_voted = models.BooleanField(default=False)
    last_voted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def generate_student_id(self):
        year = timezone.now().year
        random_num = random.randint(1000, 9999)
        return f"STU-{year}-{random_num}"
    
    def generate_registration_number(self):
        year = timezone.now().year
        random_num = random.randint(10000, 99999)
        return f"REG-{year}-{random_num}"
    
    # QR Code generation removed
    
    def save(self, *args, **kwargs):
        if not self.student_id:
            self.student_id = self.generate_student_id()
        if not self.registration_number:
            self.registration_number = self.generate_registration_number()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.full_name} ({self.student_id})"

class Candidate(models.Model):
    POSITION_CHOICES = (
        ('house_captain', 'House Captain'),
        ('vice_house_captain', 'Vice House Captain'),
        ('school_captain', 'School Captain'),
        ('school_vice_captain', 'School Vice Captain'),
    )
    
    STATUS_CHOICES = (
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    candidate_id = models.CharField(max_length=30, unique=True, blank=True)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='candidacies')
    position = models.CharField(max_length=30, choices=POSITION_CHOICES)
    house = models.ForeignKey(House, on_delete=models.CASCADE, null=True, blank=True)
    manifesto = models.TextField()
    campaign_slogan = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    profile_photo = models.ImageField(upload_to='candidates/', null=True, blank=True)
    vote_count = models.IntegerField(default=0)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_candidates')
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['student', 'position']
        ordering = ['-created_at']
    
    def generate_candidate_id(self):
        position_short = dict(self.POSITION_CHOICES)[self.position].replace(' ', '').upper()[:3]
        return f"CAN-{position_short}-{self.student.student_id.split('-')[-1]}"
    
    def save(self, *args, **kwargs):
        if not self.candidate_id:
            self.candidate_id = self.generate_candidate_id()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.student.full_name} - {self.position}"

class Election(models.Model):
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('upcoming', 'Upcoming'),
        ('active', 'Active'),
        ('locked', 'Locked'),
        ('result_published', 'Result Published'),
        ('archived', 'Archived'),
    )
    
    ELECTION_TYPES = (
        ('house_captain', 'House Captain'),
        ('vice_house_captain', 'Vice House Captain'),
        ('school_captain', 'School Captain'),
        ('school_vice_captain', 'School Vice Captain'),
    )
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    election_id = models.CharField(max_length=50, unique=True, blank=True)
    title = models.CharField(max_length=100)
    election_type = models.CharField(max_length=30, choices=ELECTION_TYPES)
    house = models.ForeignKey(House, on_delete=models.CASCADE, null=True, blank=True)
    description = models.TextField()
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    min_class_requirement = models.IntegerField(default=1)
    max_class_requirement = models.IntegerField(default=12)
    total_votes_cast = models.IntegerField(default=0)
    eligible_voters = models.IntegerField(default=0)
    candidates = models.ManyToManyField(Candidate, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    results_published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def generate_election_id(self):
        year = timezone.now().year
        type_short = dict(self.ELECTION_TYPES)[self.election_type].replace(' ', '').upper()[:2]
        return f"ELEC-{year}-{type_short}-{random.randint(100, 999)}"
    
    def save(self, *args, **kwargs):
        if not self.election_id:
            self.election_id = self.generate_election_id()
        super().save(*args, **kwargs)
    
    def is_active(self):
        now = timezone.now()
        return self.status == 'active' and self.start_date <= now <= self.end_date
    
    def __str__(self):
        return f"{self.title} ({self.election_id})"

class Block(models.Model):
    index = models.IntegerField()
    timestamp = models.FloatField()
    transactions = models.JSONField(default=list)
    proof = models.BigIntegerField()
    previous_hash = models.CharField(max_length=64)
    block_hash = models.CharField(max_length=64, unique=True)
    is_valid = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-index']
    
    def calculate_hash(self):
        block_string = json.dumps({
            'index': self.index,
            'timestamp': self.timestamp,
            'transactions': self.transactions,
            'proof': self.proof,
            'previous_hash': self.previous_hash
        }, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def __str__(self):
        return f"Block #{self.index} - {self.block_hash[:8]}"

class Blockchain(models.Model):
    chain_hash = models.CharField(max_length=64, unique=True)
    blocks = models.JSONField(default=list)
    pending_transactions = models.JSONField(default=list)
    difficulty = models.IntegerField(default=4)
    total_votes = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    @classmethod
    def get_chain(cls):
        blockchain, created = cls.objects.get_or_create(
            chain_hash=hashlib.sha256(b'genesis').hexdigest(),
            defaults={'difficulty': 4}
        )
        if created and not Block.objects.exists():
            cls.create_genesis_block(blockchain)
        return blockchain
    
    @classmethod
    def create_genesis_block(cls, blockchain):
        genesis_block = Block.objects.create(
            index=0,
            timestamp=time.time(),
            transactions=[],
            proof=100,
            previous_hash='0',
            block_hash=''
        )
        genesis_block.block_hash = genesis_block.calculate_hash()
        genesis_block.save()
        
        blockchain.blocks.append({
            'index': genesis_block.index,
            'hash': genesis_block.block_hash,
            'timestamp': genesis_block.timestamp,
            'transactions': genesis_block.transactions,
            'proof': genesis_block.proof,
            'previous_hash': genesis_block.previous_hash
        })
        blockchain.save()
        return genesis_block
    
    def proof_of_work(self, last_proof):
        proof = 0
        while not self.valid_proof(last_proof, proof):
            proof += 1
        return proof
    
    def valid_proof(self, last_proof, proof):
        guess = f'{last_proof}{proof}'.encode()
        guess_hash = hashlib.sha256(guess).hexdigest()
        return guess_hash[:self.difficulty] == "0" * self.difficulty
    
    def add_block(self, proof, previous_hash, transactions=None):
        if transactions is None:
            transactions = self.pending_transactions.copy()
        
        block = Block.objects.create(
            index=len(self.blocks),
            timestamp=time.time(),
            transactions=transactions,
            proof=proof,
            previous_hash=previous_hash,
            block_hash=''
        )
        
        block.block_hash = block.calculate_hash()
        block.save()
        
        self.blocks.append({
            'index': block.index,
            'hash': block.block_hash,
            'timestamp': block.timestamp,
            'transactions': block.transactions,
            'proof': block.proof,
            'previous_hash': block.previous_hash
        })
        
        self.pending_transactions = []
        self.total_votes += len(transactions)
        self.save()
        
        return block
    
    def add_transaction(self, voter_id, candidate_id, election_id, encrypted_vote):
        transaction = {
            'transaction_id': str(uuid.uuid4()),
            'voter_id': voter_id,
            'candidate_id': candidate_id,
            'election_id': election_id,
            'encrypted_vote': encrypted_vote,
            'timestamp': time.time(),
            'vote_hash': hashlib.sha256(f"{voter_id}{candidate_id}{election_id}{time.time()}".encode()).hexdigest()
        }
        self.pending_transactions.append(transaction)
        self.save()
        return transaction
    
    def mine(self):
        if not self.blocks:
            self.create_genesis_block(self)
        
        last_block_data = self.blocks[-1]
        last_block = Block.objects.get(block_hash=last_block_data['hash'])
        last_proof = last_block.proof
        
        proof = self.proof_of_work(last_proof)
        previous_hash = last_block.block_hash
        
        block = self.add_block(proof, previous_hash)
        return block
    
    def is_chain_valid(self):
        for i in range(1, len(self.blocks)):
            current_block = Block.objects.get(block_hash=self.blocks[i]['hash'])
            previous_block = Block.objects.get(block_hash=self.blocks[i-1]['hash'])
            
            if current_block.previous_hash != previous_block.block_hash:
                return False
            if current_block.block_hash != current_block.calculate_hash():
                return False
        return True

class Vote(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    vote_hash = models.CharField(max_length=64, unique=True, blank=True)
    voter = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='votes')
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name='received_votes')
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name='votes')
    block = models.ForeignKey(Block, on_delete=models.CASCADE)
    transaction_index = models.IntegerField()
    encrypted_vote_data = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    device_fingerprint = models.CharField(max_length=255, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['voter', 'election']
    
    def generate_vote_hash(self):
        vote_string = f"{self.voter.id}{self.candidate.id}{self.election.id}{self.timestamp}"
        return hashlib.sha256(vote_string.encode()).hexdigest()
    
    def save(self, *args, **kwargs):
        if not self.vote_hash:
            self.vote_hash = self.generate_vote_hash()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Vote {self.vote_hash[:8]}"

class VoteReceipt(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    receipt_id = models.CharField(max_length=50, unique=True, blank=True)
    vote = models.OneToOneField(Vote, on_delete=models.CASCADE)
    receipt_hash = models.CharField(max_length=64, unique=True, blank=True)
    block_hash = models.CharField(max_length=64)
    transaction_hash = models.CharField(max_length=64)
    # QR Code removed
    created_at = models.DateTimeField(auto_now_add=True)
    
    def generate_receipt_hash(self):
        receipt_string = f"{self.receipt_id}{self.vote.vote_hash}{self.created_at}"
        return hashlib.sha256(receipt_string.encode()).hexdigest()
    
    def save(self, *args, **kwargs):
        if not self.receipt_id:
            self.receipt_id = f"RCPT-{uuid.uuid4().hex[:8].upper()}"
        if not self.receipt_hash:
            self.receipt_hash = self.generate_receipt_hash()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Receipt {self.receipt_id}"

class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('info', 'Info'),
        ('success', 'Success'),
        ('warning', 'Warning'),
        ('error', 'Error'),
    )
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=100)
    message = models.TextField()
    notification_type = models.CharField(max_length=10, choices=NOTIFICATION_TYPES, default='info')
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"

class AuditLog(models.Model):
    ACTION_CHOICES = (
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('vote', 'Vote Cast'),
        ('create_election', 'Create Election'),
        ('approve_candidate', 'Approve Candidate'),
        ('reject_candidate', 'Reject Candidate'),
        ('publish_result', 'Publish Result'),
        ('add_student', 'Add Student'),
        ('delete_student', 'Delete Student'),
        ('verify_blockchain', 'Verify Blockchain'),
        ('start_election', 'Start Election'),
        ('lock_election', 'Lock Election'),
    )
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    details = models.JSONField(default=dict)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    device_info = models.CharField(max_length=500, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.user.username if self.user else 'Unknown'} - {self.action} at {self.timestamp}"
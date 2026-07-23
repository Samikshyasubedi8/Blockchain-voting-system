from rest_framework import serializers
from .models import *

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role', 'profile_photo', 'is_active']

class HouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = House
        fields = '__all__'

class StudentSerializer(serializers.ModelSerializer):
    house_name = serializers.CharField(source='house.name', read_only=True)
    
    class Meta:
        model = Student
        fields = '__all__'
        read_only_fields = ['student_id', 'registration_number', 'qr_code']

class CandidateSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_house = serializers.CharField(source='student.house.name', read_only=True)
    position_label = serializers.CharField(source='get_position_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Candidate
        fields = [
            'id', 'student', 'student_name', 'student_house',
            'position', 'position_label', 'house',
            'manifesto', 'campaign_slogan', 'profile_photo',
            'status', 'status_label', 'approved_by',
            'approved_at', 'rejection_reason', 'vote_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'vote_count', 'created_at', 'updated_at']

class ElectionSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    election_type_display = serializers.CharField(source='get_election_type_display', read_only=True)
    candidates_details = CandidateSerializer(source='candidates', many=True, read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    house_name = serializers.CharField(source='house.name', read_only=True, allow_null=True)
    
    class Meta:
        model = Election
        fields = '__all__'
        read_only_fields = ['election_id', 'total_votes_cast']

class BlockSerializer(serializers.ModelSerializer):
    class Meta:
        model = Block
        fields = '__all__'

class VoteSerializer(serializers.ModelSerializer):
    voter_name = serializers.CharField(source='voter.full_name', read_only=True)
    candidate_name = serializers.CharField(source='candidate.student.full_name', read_only=True)
    election_title = serializers.CharField(source='election.title', read_only=True)
    
    class Meta:
        model = Vote
        fields = '__all__'
        read_only_fields = ['vote_hash', 'timestamp']

class VoteReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoteReceipt
        fields = ['receipt_id', 'vote', 'receipt_hash', 'block_hash', 'transaction_hash', 'created_at']
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Convert UUID to string
        if 'vote' in data and data['vote']:
            data['vote'] = str(data['vote'])
        return data

class VoteCastSerializer(serializers.Serializer):
    candidate_id = serializers.UUIDField()
    election_id = serializers.UUIDField() 
    
    def validate(self, data):
        election = Election.objects.filter(id=data['election_id'], status='active').first()
        if not election:
            raise serializers.ValidationError("Election is not active")
        if not election.is_active():
            raise serializers.ValidationError("Election is not currently active")
        return data

class CandidateApplicationSerializer(serializers.Serializer):
    position = serializers.ChoiceField(choices=Candidate.POSITION_CHOICES)
    house_id = serializers.UUIDField(required=False, allow_null=True)
    manifesto = serializers.CharField(max_length=5000)
    campaign_slogan = serializers.CharField(max_length=200)
    profile_photo = serializers.ImageField(required=False)
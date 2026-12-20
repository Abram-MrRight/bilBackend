from rest_framework import serializers

from django.conf import settings
from .models import Announcement, ChargeRule, Country, Currency, Transaction, UploadProofStep, User, Proof, Agent, CompanyInfo, StatusUpdate, WhatsAppContact, SavedReceiver, SupportConversation, SupportMessage
from django.contrib.auth import authenticate
from .models import Proof, ProofRead, User

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'fullname', 'email', 'phone_number', 'role', 'location', 'profile_image']


# Registration Serializer

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    fullname = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ['fullname', 'email', 'phone_number', 'password', 'location']

    def create(self, validated_data):
        # fullname/phone_number/location can be added later from Profile —
        # default fullname to the email's local part so the NOT NULL column
        # is satisfied without requiring it from the signup form.
        fullname = validated_data.get('fullname') or validated_data['email'].split('@')[0]
        user = User.objects.create_user(
            email=validated_data['email'],
            fullname=fullname,
            password=validated_data['password'],
            phone_number=validated_data.get('phone_number'),
            location=validated_data.get('location'),
            role='client'
        )
        return user


# Login Serializer

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        email = data.get('email', '').strip().lower()
        password = data.get('password')

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError("Email not found")

        if not user.check_password(password):
            raise serializers.ValidationError("Incorrect password")

        data['user'] = user
        return data

class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['fullname', 'email', 'phone_number', 'location', 'profile_image', 'role']
        extra_kwargs = {
            'role': {'required': False},
            'profile_image': {'required': False},
        }

    def update(self, instance, validated_data):
        request_user = self.context['request'].user

        # Only orgAdmin can change role
        if 'role' in validated_data and request_user.role != 'orgAdmin':
            validated_data.pop('role')

        # Handle profile image upload
        profile_image = validated_data.pop('profile_image', None)
        if profile_image:
            instance.profile_image = profile_image

        return super().update(instance, validated_data)

class ProofSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    sender_phone = serializers.SerializerMethodField()
    sender_email = serializers.SerializerMethodField()
    charge_amount = serializers.SerializerMethodField()
    net_amount = serializers.SerializerMethodField()

    # Add this so the API can accept country_id on POST
    country_id = serializers.PrimaryKeyRelatedField(
        queryset=Country.objects.all(),
        write_only=True,
        source='country'  # maps country_id to the country foreign key
    )

    # Optional: for GET, serialize country as nested object
    country = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Proof
        fields = [
            'id', 'user', 'user_id', 'sender_phone', 'sender_email', 'image', 'sender_name',
            'receiver_name', 'receiver_email', 'receiver_contact', 'amount', 'currency',
            'charge_amount', 'net_amount', 'country', 'country_id',
            'status', 'status_note', 'notes', 'created_at', 'updated_at'
        ]

    def get_sender_phone(self, obj):
        return obj.user.phone_number if obj.user else None

    def get_sender_email(self, obj):
        return obj.user.email if obj.user else None

    def _charge_rule(self, obj):
        return (
            ChargeRule.objects
            .filter(currency__code__iexact=str(obj.currency).strip())
            .order_by('id')
            .first()
        )

    def get_charge_amount(self, obj):
        rule = self._charge_rule(obj)
        return str(rule.calculate_charge(obj.amount)) if rule else None

    def get_net_amount(self, obj):
        rule = self._charge_rule(obj)
        if not rule:
            return None
        charge = rule.calculate_charge(obj.amount)
        return str(max(obj.amount - charge, 0))

class ProofStatusUpdateSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Proof
        fields = ['status', 'status_note']
    
    def validate_status(self, value):
        valid_statuses = [
            'pending',
            'money_received',
            'receiver_contacted',
            'money_delivered',
        ]

        if value not in valid_statuses:
            raise serializers.ValidationError(
                f"Status must be one of: {', '.join(valid_statuses)}"
            )

        return value

class ProofReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProofRead
        fields = ['proof', 'user', 'is_read', 'read_at']

class CountrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = ['id', 'name', 'code']

class CurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = ['id', 'name', 'code', 'symbol']

class ChargeRuleSerializer(serializers.ModelSerializer):
    country_name = serializers.CharField(source='country.name', read_only=True)
    currency = serializers.CharField(source='currency.code', read_only=True)

    class Meta:
        model = ChargeRule
        fields = ['id', 'country_name', 'currency', 'min_amount', 'max_amount', 'charge_amount', 'charge_percentage']

class AnnouncementSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Announcement
        fields = ['id', 'title', 'description', 'image', 'image_url', 'created_by', 'is_active', 'start_at', 'end_at', 'created_at', 'updated_at']
        read_only_fields = ['created_by', 'created_at', 'updated_at', 'image_url']

    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image:
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None
    
class SavedReceiverSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedReceiver
        fields = ['id', 'name', 'phone', 'city', 'last_used_at', 'created_at', 'updated_at']
        read_only_fields = ['id', 'last_used_at', 'created_at', 'updated_at']

    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError('Name is required.')
        return value.strip()

    def validate_phone(self, value):
        if not value.strip():
            raise serializers.ValidationError('Phone number is required.')
        return value.strip()


class AgentSerializer(serializers.ModelSerializer):
    full_logo_url = serializers.SerializerMethodField()

    class Meta:
        model = Agent
        fields = ['id', 'name', 'account_name', 'phone', 'email', 'logo_image', 'notes', 'full_logo_url']

    def get_full_logo_url(self, obj):
        if obj.logo_image:
            return f"{settings.MEDIA_URL}{obj.logo_image}"
        return f"{settings.STATIC_URL}images/logo.png"
    

class CompanyInfoSerializer(serializers.ModelSerializer):
    full_logo_url = serializers.SerializerMethodField()

    class Meta:
        model = CompanyInfo
        fields = ['id', 'type', 'title', 'content', 'icon', 'color', 'logo_image', 'full_logo_url']

    def get_full_logo_url(self, obj):
        if obj.logo_image:
            return f"{settings.MEDIA_URL}{obj.logo_image.name}"
        return None
    
class UploadProofStepSerializer(serializers.ModelSerializer):
    class Meta:
        model = UploadProofStep
        fields = ['step_number', 'title', 'description', 'icon', 'color']

class WhatsAppContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = WhatsAppContact
        fields = ['id', 'name', 'phone_number', 'created_at', 'updated_at']

class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = '__all__'


class SupportMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportMessage
        fields = ['id', 'sender', 'body', 'created_at']
        read_only_fields = fields


class SupportConversationSerializer(serializers.ModelSerializer):
    messages = SupportMessageSerializer(many=True, read_only=True)

    class Meta:
        model = SupportConversation
        fields = ['id', 'created_at', 'updated_at', 'messages']
        read_only_fields = fields


class SupportMessageCreateSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=4000, min_length=1)
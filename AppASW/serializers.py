from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers, viewsets
from .models import Magazine, Usuario, Thread, Comment
from rest_framework.filters import OrderingFilter
from django.db.models import Count, F
    

class ThreadSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    boosts_count = serializers.SerializerMethodField()
    upvotes_count = serializers.SerializerMethodField()
    downvotes_count = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    magazine_name = serializers.SerializerMethodField()
    boosted = serializers.SerializerMethodField()
    upvoted = serializers.SerializerMethodField()
    downvoted = serializers.SerializerMethodField()
    
    def get_created_by_name(self, obj):
        return obj.created_by.user.username
    
    def get_boosts_count(self, obj):
        return obj.impulsos.count()
    
    def get_downvotes_count(self, obj):
        return obj.downvotes.count()
    
    def get_upvotes_count(self, obj):
        return obj.upvotes.count()
    
    def get_comments_count(self, obj):
        return obj.comments.count()
    
    def get_magazine_name(self, obj):
        return obj.magazine.name
    
    def get_boosted(self, obj):
        user = self.context['request'].user
        if user.is_authenticated:
            return obj.user_boosted(user)
        return False
    def get_upvoted(self, obj):
        user = self.context['request'].user
        if user.is_authenticated:
            return obj.user_upvoted(user)
        return False
    
    def get_downvoted(self, obj):
        user = self.context['request'].user
        if user.is_authenticated:
            return obj.user_downvoted(user)
        return False   
     
    def create(self, validated_data):
        magazine_name = validated_data.pop('magazine_name')
        magazine = Magazine.objects.get(name=magazine_name)
        thread = Thread.objects.create(magazine=magazine, **validated_data)
        return thread

    class Meta:
        model = Thread
        fields = ['id', 'title', 'url', 'body', 'created', 'magazine_name', 'created_by_name', 'boosts_count', 'upvotes_count', 'downvotes_count', 'comments_count','boosted','upvoted','downvoted']
        read_only_fields = ['created']

class NewThreadSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    boosts_count = serializers.SerializerMethodField()
    upvotes_count = serializers.SerializerMethodField()
    downvotes_count = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    magazine_name = serializers.CharField(max_length=25,write_only=True)
    boosted = serializers.SerializerMethodField()
    upvoted = serializers.SerializerMethodField()
    downvoted = serializers.SerializerMethodField()
    
    def get_created_by_name(self, obj):
        return obj.created_by.user.username
    
    def get_boosts_count(self, obj):
        return obj.impulsos.count()
    
    def get_downvotes_count(self, obj):
        return obj.downvotes.count()
    
    def get_upvotes_count(self, obj):
        return obj.upvotes.count()
    
    def get_comments_count(self, obj):
        return obj.comments.count()
    
    def get_boosted(self, obj):
        user = self.context['request'].user
        if user.is_authenticated:
            return obj.user_boosted(user)
        return False
    def get_upvoted(self, obj):
        user = self.context['request'].user
        if user.is_authenticated:
            return obj.user_upvoted(user)
        return False
    
    def get_downvoted(self, obj):
        user = self.context['request'].user
        if user.is_authenticated:
            return obj.user_downvoted(user)
        return False   
     
    def create(self, validated_data):
        magazine_name = validated_data.pop('magazine_name')
        magazine = Magazine.objects.get(name=magazine_name)
        thread = Thread.objects.create(magazine=magazine, **validated_data)
        return thread

    class Meta:
        model = Thread
        fields = ['id', 'title', 'url', 'body', 'created', 'magazine_name', 'created_by_name', 'boosts_count', 'upvotes_count', 'downvotes_count', 'comments_count','boosted','upvoted','downvoted']
        read_only_fields = ['created']

class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
   
    class Meta:
        model = Usuario
        fields = ['username', 'bio', 'cover', 'avatar']
        
class UserProfileEditSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', required=False)
    avatar = serializers.FileField(allow_empty_file=True, required=False)
    cover = serializers.FileField(allow_empty_file=True, required=False)
    bio = serializers.CharField(max_length=5000, required=False)
    
    class Meta:
        model = Usuario
        fields = ['username', 'bio', 'cover', 'avatar']
        

class MagazineSerializer(serializers.ModelSerializer):
    is_subscribed = serializers.SerializerMethodField(read_only=True)
    total_threads_count = serializers.IntegerField(read_only=True)
    total_comments_count = serializers.IntegerField(read_only=True)
    total_subscriber_count = serializers.IntegerField(read_only=True)

    def get_is_subscribed(self, obj):
        user = self.context['request'].user
        if user.is_authenticated:
            return obj.is_subscribed(user)
        return False
    
    def get_total_subscriber_count(self, obj):
        return obj.total_subscriber_count()

    def get_total_comments_count(self, obj):
        return obj.total_comments_count()
    
    def get_total_threads_count(self, obj):
        return obj.total_threads_count()
    
    def create(self, validated_data):
        return Magazine.objects.create(**validated_data)
    
    class Meta:
        model = Magazine
        fields = ['name', 'title', 'description', 'rules', 'is_subscribed','total_subscriber_count', 'total_threads_count', 'total_comments_count']


class CommentSerializer(serializers.ModelSerializer):
    thread = serializers.PrimaryKeyRelatedField(read_only=True) #De esta forma no se requiere en el post ya se lo asignamols nostros
    created_by_name = serializers.SerializerMethodField()
    created_by_name_photo = serializers.SerializerMethodField()
    created = serializers.DateTimeField(read_only=True)
    downvotes_count = serializers.SerializerMethodField()
    upvotes_count = serializers.SerializerMethodField()
    boosts_count = serializers.SerializerMethodField()
    boosted = serializers.SerializerMethodField()
    upvoted = serializers.SerializerMethodField()
    downvoted = serializers.SerializerMethodField()

    def get_created_by_name(self, obj):
        return obj.user.user.username
    
    def get_created_by_name_photo(self, obj):
        if obj.user.avatar:
            return obj.user.avatar.url
        return None
    
    def get_downvotes_count(self, obj):
        return obj.downvotes.count()
    
    def get_upvotes_count(self, obj):
        return obj.upvotes.count()
    
    def get_boosts_count(self, obj):
        return obj.impulsos.count()
    
    def get_boosted(self, obj):
        user = self.context['request'].user
        if user.is_authenticated:
            return obj.user_boosted(user)
        return False
    def get_upvoted(self, obj):
        user = self.context['request'].user
        if user.is_authenticated:
            return obj.user_upvoted(user)
        return False
    
    def get_downvoted(self, obj):
        user = self.context['request'].user
        if user.is_authenticated:
            return obj.user_downvoted(user)
        return False   

    class Meta:
        model = Comment
        fields = ('id', 'thread', 'comment', 'created', 'boosts_count', 'upvotes_count','downvotes_count', 'created_by_name', 'created_by_name_photo', 'children', 'boosted', 'upvoted', 'downvoted')

CommentSerializer._declared_fields['children'] = CommentSerializer(many=True, required=False,read_only = True)

class NumTBCSerializer(serializers.ModelSerializer):
    count_comentaris = serializers.SerializerMethodField(read_only=True)
    count_threads = serializers.SerializerMethodField(read_only=True)
    count_boosted = serializers.SerializerMethodField(read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    
    def get_count_comentaris(self, obj):
        return obj.comments.count()

    def get_count_threads(self, obj):
        return obj.threads.count()

    def get_count_boosted(self, obj):
        return obj.impulse.count()
    
    class Meta:
        model = Usuario
        fields = ['username', 'count_comentaris', 'count_threads', 'count_boosted']
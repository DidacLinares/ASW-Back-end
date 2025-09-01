from django.contrib import messages
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse, HttpResponseRedirect
from django.contrib.auth import logout
from django.urls import reverse
from .forms import ThreadForm, LinkForm, MagazineForm, CommentForm, UsuarioForm, UserForm
from .models import Magazine, Thread, Comment, User
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Count
from django.db.models import F
from django.db.models import Q
from django.shortcuts import render, redirect
from django.utils import timezone
from .models import Thread, Magazine, Usuario
from rest_framework import generics, status
from AppASW.serializers import *
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated,AllowAny
from django.db import IntegrityError
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.authtoken.models import Token


class BoostThread(generics.GenericAPIView):
    serializer_class = ThreadSerializer
    permission_classes = [IsAuthenticated]

    def post(self,request,thread_id):
        thread = get_object_or_404(Thread, id=thread_id)
        usuario = Usuario.objects.get(user=request.user)

        if usuario not in thread.impulsos.all():
            thread.impulsos.add(usuario)
        else:
            thread.impulsos.remove(usuario)
        thread.save()
        serializer = self.get_serializer(thread, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
    
class UpvoteThread(generics.GenericAPIView):
    serializer_class = ThreadSerializer
    permission_classes = [IsAuthenticated]

    def post(self,request,thread_id):
        thread = get_object_or_404(Thread, id=thread_id)
        usuario = Usuario.objects.get(user=request.user)

        if usuario not in thread.upvotes.all():
            if usuario in thread.downvotes.all():
                thread.downvotes.remove(usuario)
            thread.upvotes.add(usuario)
        else:
            thread.upvotes.remove(usuario)
        thread.save()
        serializer = serializer = ThreadSerializer(thread, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def get(self, request):
        usuario = Usuario.objects.get(user=request.user)
        upvotes = usuario.upvotes.all()
        serializer = ThreadSerializer(upvotes, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

class UserAndTokenView(generics.GenericAPIView):

    def get(self, request):
        tokens = Token.objects.all()

        token_data = [{ 'user': token.user.username, 'token': token.key } for token in tokens]

        return Response({'tokens': token_data})


class DownVoteThread(generics.GenericAPIView):
    serializer_class = ThreadSerializer
    permission_classes = [IsAuthenticated]

    def post(self,request,thread_id):
        thread = get_object_or_404(Thread, id=thread_id)
        usuario = Usuario.objects.get(user=request.user)

        if usuario not in thread.downvotes.all():
            if usuario in thread.upvotes.all():
                thread.upvotes.remove(usuario)
            thread.downvotes.add(usuario)
        else:
            thread.downvotes.remove(usuario)
        thread.save()
        serializer = serializer = ThreadSerializer(thread, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

class UserDownVotes(generics.GenericAPIView):
    serializer_class = ThreadSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = Usuario.objects.get(user=request.user)
        downvoted_threads = Thread.objects.filter(downvotes=usuario)
        serializer = ThreadSerializer(downvoted_threads, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
    
class UserUpVotes(generics.GenericAPIView):
    serializer_class = ThreadSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = Usuario.objects.get(user=request.user)
        upvoted_threads = Thread.objects.filter(upvotes=usuario)
        serializer = ThreadSerializer(upvoted_threads, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
    

        
class ViewThread(generics.GenericAPIView):
    def get_serializer_class(self):
        if self.request.method == 'PUT':
            return NewThreadSerializer
        else: 
            return ThreadSerializer
        
    def get_permissions(self):
        if self.request.method == 'GET':
            self.permission_classes = [AllowAny,]
        else: 
            self.permission_classes = [IsAuthenticated,]
        return super(ViewThread, self).get_permissions()

    def get(self,request,thread_id):
        thread = get_object_or_404(Thread, id=thread_id)
        serializer = self.get_serializer(thread,context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self,request,thread_id):
        new_title = request.data.get('title')
        new_url = request.data.get('url')
        new_body = request.data.get('body')
        new_magazine_name = request.data.get('magazine_name')

        user = request.user

        thread = get_object_or_404(Thread, id=thread_id)

        if user.id != thread.created_by.user.id:
            return Response({"error": "Unauthorized to edit this thread"}, status=status.HTTP_403_FORBIDDEN)

        if new_title is not None:
            thread.title = new_title
        if new_url is not None:
            validator = URLValidator()
            try:
                validator(new_url)
            except ValidationError:
                return Response({"error": "Invalid URL format"}, status=status.HTTP_400_BAD_REQUEST)
            thread.url = new_url
        if new_body is not None:
            thread.body = new_body
        if new_magazine_name is not None:
            try:
                magazine = Magazine.objects.get(name=new_magazine_name)
                thread.magazine = magazine
            except Magazine.DoesNotExist:
                return Response({"error": "Magazine with this name does not exist"}, status=status.HTTP_400_BAD_REQUEST)
            
        thread.save()

        serializer = ThreadSerializer(thread, context={'request': request})

        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def delete(self,request,thread_id):
        thread = get_object_or_404(Thread, id=thread_id)
        if request.user.id != thread.created_by_id:
            return Response({"error": "Unauthorized to delete this thread"}, status=status.HTTP_403_FORBIDDEN)
        
        thread.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)   
    
class SearchThreadsView(generics.ListAPIView):
    serializer_class = ThreadSerializer

    def get_permissions(self):
        self.permission_classes = [AllowAny,]
        return super(SearchThreadsView, self).get_permissions()

    def get_queryset(self):
        query = self.request.query_params.get('q', '')
        filter_by = self.request.query_params.get('filter_by')
        link_filter = self.request.query_params.get('link_filter')

        threads = Thread.objects.all()

        if query:
            threads = threads.filter(Q(title__icontains=query) | Q(body__icontains=query))

        if filter_by == 'newest':
                threads = threads.order_by('-created')
        elif filter_by == 'commented':
                threads = threads.annotate(num_comments=Count('comments')).order_by('-num_comments')
        elif filter_by == 'top':
            threads = threads.annotate(
                upvotes_count=Count('upvotes'),
                downvotes_count=Count('downvotes')
            ).annotate(
                difference=F('upvotes_count') - F('downvotes_count')
            ).order_by('-difference')

        if link_filter == 'links':
            threads = threads.exclude(url=None)
        elif link_filter == 'threads':
            threads = threads.filter(Q(url='') | Q(url=None))

        return threads
    
class ListThreadsView(generics.ListCreateAPIView):
    serializer_class = ThreadSerializer
    
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return ThreadSerializer  # Serializer per a GET
        elif self.request.method == 'POST':
            return NewThreadSerializer  # Serializer per a POST

    def get_permissions(self):
        if self.request.method == 'POST':
            self.permission_classes = [IsAuthenticated,]
        else: 
            self.permission_classes = [AllowAny,]
        return super(ListThreadsView, self).get_permissions()

    def get_queryset(self):
        threads = Thread.objects.annotate(
            comments_count=Count('comments'),
            upvotes_count=Count('upvotes'),
            downvotes_count=Count('downvotes')
        ).annotate(
            difference=F('upvotes_count') - F('downvotes_count')
        ).all()
        
        #?filter_by=newest&link_filter=threads

        filter_by = self.request.query_params.get('filter_by')
        if filter_by == 'newest':
            threads = threads.order_by('-created')
        elif filter_by == 'commented':
            threads = threads.order_by('-comments_count')
        elif filter_by == 'top':
            threads = threads.order_by('-difference')

        link_filter = self.request.query_params.get('link_filter')
        if link_filter == 'links':
            threads = threads.exclude(url=None)
        elif link_filter == 'threads':
            threads = threads.filter(url=None)
            
        if not filter_by and not link_filter:
            threads = threads.order_by('-difference')
        return threads
    
    def post(self,request):
        if not request.user.is_authenticated: 
            return Response({"error": "You are not authenticated"}, status=status.HTTP_401_UNAUTHORIZED)
        magazine_name = request.data.get('magazine_name')
        serializer = self.get_serializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            try:
                magazine = Magazine.objects.get(name=magazine_name)
            except Magazine.DoesNotExist:
                return Response({"magazine_name": f"No magazine found with name '{magazine_name}'."}, status=status.HTTP_404_NOT_FOUND)
            serializer.validated_data['created_by'] = request.user.usuario
            serializer.validated_data['created'] = timezone.now()
            serializer.validated_data['magazine_name'] = magazine_name
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                    
class UserProfile(generics.RetrieveUpdateAPIView):
    parser_classes = [MultiPartParser, FormParser]
    
    def get_serializer_class(self):
        if self.request.method == 'PUT':
            return UserProfileEditSerializer
        return UserProfileSerializer
    
    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request, *args, **kwargs):
        username = self.kwargs.get('username')
        if username:
            user = get_object_or_404(User, username=username)
            serializer = self.get_serializer(user.usuario)
            return Response({"profile": serializer.data}, status=status.HTTP_200_OK)
        else:
            return Response({"error": "No username provided"}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, *args, **kwargs):
        
        username = self.kwargs.get('username')
        if (username and request.user.username != username) or not username:
            return Response({"error": "Unauthorized to edit this profile"}, status=status.HTTP_403_FORBIDDEN)
        
        user = request.user
        usuario = Usuario.objects.get(user=user)

        newUsername = request.data.get('username')
        newAvatar = request.FILES.get('avatar')
        newBio = request.data.get('bio')
        newCover = request.FILES.get('cover')

        if newUsername and newUsername != user.username:
            try:
                user.username = newUsername
                user.save()
            except IntegrityError:
                return Response({"error": "Username already exists"}, status=status.HTTP_400_BAD_REQUEST)

        if newBio is not None:
            usuario.bio = newBio
        if newAvatar:
            usuario.avatar = newAvatar
        if newCover:
            usuario.cover = newCover

        usuario.save()
        serializer = self.get_serializer(user.usuario)
        return Response({"profile": serializer.data}, status=status.HTTP_200_OK)

class UserThreadsListView(generics.ListAPIView):
    serializer_class = ThreadSerializer

    def get_queryset(self):
        username = self.kwargs.get('username')
        user_profile = get_object_or_404(User, username=username)
        
        threads = Thread.objects.annotate(
            comments_count=Count('comments'),
            upvotes_count=Count('upvotes'),
            downvotes_count=Count('downvotes')
        ).annotate(
            difference=F('upvotes_count') - F('downvotes_count')
        ).filter(created_by = user_profile.usuario)
        
        filter_by = self.request.query_params.get('filter_by')
        if filter_by == 'newest':
            threads = threads.order_by('-created')
        elif filter_by == 'commented':
            threads = threads.order_by('-comments_count')
        elif filter_by == 'top':
            threads = threads.order_by('-difference')

        link_filter = self.request.query_params.get('link_filter')
        if link_filter == 'links':
            threads = threads.exclude(url=None)
        elif link_filter == 'threads':
            threads = threads.filter(url=None)
            
        if not filter_by and not link_filter:
            threads = threads.order_by('-difference')
            
        return threads
 
class UserCommentsListView(generics.ListAPIView):
    serializer_class = CommentSerializer

    def get_queryset(self):

        username = self.kwargs.get('username')
        user_profile = get_object_or_404(User, username=username)
        
        filter_by = self.request.query_params.get('filter_by') 
               
        if filter_by == 'newest':
            return Comment.objects.filter(user=user_profile.usuario).order_by('-created')
        elif filter_by == 'votes':
            return Comment.objects.filter(user=user_profile.usuario).annotate(votes=Count('upvotes')).order_by('-votes')
        elif filter_by == 'oldest':
            return Comment.objects.filter(user=user_profile.usuario).order_by('created')

        return Comment.objects.filter(user=user_profile.usuario).order_by('-created')

class UserBoostListView(generics.ListAPIView):
    serializer_class = ThreadSerializer
    permission_classes = [IsAuthenticated]
    def get_queryset(self):
        username = self.kwargs['username']
        user_profile = get_object_or_404(User, username=username)
        if self.request.user.username != username:
            self.permission_denied(
                self.request,
                message="Unauthorized to access this user's data"
            )
                
        threads = Thread.objects.annotate(
            comments_count=Count('comments'),
            upvotes_count=Count('upvotes'),
            downvotes_count=Count('downvotes')
        ).annotate(
            difference=F('upvotes_count') - F('downvotes_count')
        ).filter(impulsos=user_profile.usuario)
        
        filter_by = self.request.query_params.get('filter_by')
        if filter_by == 'newest':
            threads = threads.order_by('-created')
        elif filter_by == 'commented':
            threads = threads.order_by('-comments_count')
        elif filter_by == 'top':
            threads = threads.order_by('-difference')

        link_filter = self.request.query_params.get('link_filter')
        if link_filter == 'links':
            threads = threads.exclude(url=None)
        elif link_filter == 'threads':
            threads = threads.filter(url=None)
            
        if not filter_by and not link_filter:
            threads = threads.order_by('-difference')
        
        return threads
    
class UserNumtListView(generics.ListAPIView):
    serializer_class = NumTBCSerializer
    
    def get_queryset(self):
        username = self.kwargs.get('username')
        user = get_object_or_404(User, username=username)
        return Usuario.objects.filter(user=user)

class commentsThread(generics.ListCreateAPIView):
    serializer_class = CommentSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            self.permission_classes = [IsAuthenticated,]
        else:
            self.permission_classes = [AllowAny,]
        return super(commentsThread, self).get_permissions()
    
    def get(self, request, *args, **kwargs):
        thread_id = self.kwargs['thread_id']
        try:
            thread = Thread.objects.get(pk=thread_id)
        except Thread.DoesNotExist:
            return Response({"error": "No thread with that thread_id found"}, status=status.HTTP_404_NOT_FOUND)
        sort_by = self.request.GET.get('sort_by', 'newest')
        parent_comments = self._get_parent_comments(thread, sort_by)
        if isinstance(parent_comments, Response):
            return parent_comments
        child_comments = thread.comments.exclude(parent_id=None)
        comments = list(parent_comments) + list(child_comments)
        comments_tree = self._organize_comments_tree(comments)
        serializer = CommentSerializer(comments_tree, many=True, context={'request': request})
        return Response(serializer.data)
    
    def post(self,request,thread_id):
        return self._createComment(request, thread_id)

    def _get_parent_comments(self,thread, sort_by):
        parent_comments = thread.comments.filter(parent_id=None)

        if sort_by == 'newest':
            return parent_comments.order_by('-created')
        elif sort_by == 'oldest':
            return parent_comments.order_by('created')
        elif sort_by == 'upvotes':
            return parent_comments.annotate(votes=Count('upvotes')).order_by('-votes')
        else:
            return Response({"message": "Invalid sort_by parameter, valid values are newest, oldest and upvotes"}, status=status.HTTP_400_BAD_REQUEST)

    def _organize_comments_tree(self,comments):
    
        comment_map = {}
        for comment in comments:
            if comment.parent_id not in comment_map:
                comment_map[comment.parent_id] = []
            comment_map[comment.parent_id].append(comment)

        def build_tree(parent_id):
            tree = []
            if parent_id in comment_map:
                for comment in comment_map[parent_id]:
                    comment.children = build_tree(comment.id)
                    tree.append(comment)
            return tree

        comments_tree = build_tree(None)

        return comments_tree

    def _createComment(self, request, thread_id):
        try:
            thread = Thread.objects.get(pk=thread_id)
        except Thread.DoesNotExist:
            return Response({"message": "No thread with that thread_id found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save(thread=thread, user=request.user.usuario, created = timezone.now())
            return Response({"message": "Comment created successfully", "data": serializer.data}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class commentActions(generics.GenericAPIView):
    serializer_class = CommentSerializer

    def get_permissions(self):
        if self.request.method in ['POST', 'PUT', 'DELETE']:
            self.permission_classes = [IsAuthenticated,]
        elif self.request.method == 'GET':
            self.permission_classes = [AllowAny,]
        return super(commentActions, self).get_permissions()    

    def _get_comment(self, thread_id, comment_id):
        try: 
            thread = Thread.objects.get(pk=thread_id)
        except Thread.DoesNotExist:
            return Response({"message": "No thread with that thread_id found"}, status=status.HTTP_404_NOT_FOUND)
        try:
            comment = Comment.objects.get(pk=comment_id)
        except Comment.DoesNotExist:
            return Response({"message": "No comment with that comment_id found"}, status=status.HTTP_404_NOT_FOUND)
        
        if comment.thread != thread:
            return Response({"error": "Comment does not belong to the thread"}, status=status.HTTP_400_BAD_REQUEST)
        return comment
        
    def get(self,request,thread_id,comment_id):
        comment = self._get_comment(thread_id, comment_id)
        if isinstance(comment, Response):
            return comment
        else:
            return self._getComment(comment)
    
    def post(self,request,thread_id,comment_id):
        comment = self._get_comment(thread_id, comment_id)
        if isinstance(comment, Response):
            return comment
        else:
            return self._createReply(request, comment)
    
    def put(self,request,thread_id,comment_id):
        comment = self._get_comment(thread_id, comment_id)
        if isinstance(comment, Response):
            return comment
        else:
            return self._editComment(request, comment)
    
    def delete(self,request,thread_id,comment_id):
        comment = self._get_comment(thread_id, comment_id)
        if isinstance(comment, Response):
            return comment
        else:
            return self._deleteComment(request, comment)

    def _getComment(self, comment):
        serializer = self.get_serializer(comment)
        return Response({"message": "Successful", "data": serializer.data}, status=status.HTTP_200_OK)
    
    def _createReply(self, request, comment):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save(thread=comment.thread, user=request.user.usuario, parent=comment, created = timezone.now())
            return Response({"message": "Reply created successfully", "data": serializer.data}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def _editComment(self, request, comment):
        if request.user.usuario == comment.user:
            serializer = self.get_serializer(comment, data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response({"message": "Successful", "data": serializer.data}, status=status.HTTP_200_OK)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"error": "Unauthorized to edit this comment"}, status=status.HTTP_403_FORBIDDEN)

    def _deleteComment(self, request, comment):
        if request.user.usuario == comment.user:
            comment.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({"error" :"Unauthorized to delete this comment"}, status=status.HTTP_403_FORBIDDEN)

class voteUpComment(generics.GenericAPIView):
    serializer_class = CommentSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            self.permission_classes = [IsAuthenticated,]
        return super(voteUpComment, self).get_permissions()

    def _get_comment(self, thread_id, comment_id):
        thread = get_object_or_404(Thread, pk=thread_id)
        comment = get_object_or_404(Comment, pk=comment_id)
        if comment.thread != thread:
            return Response("Comment does not belong to the thread", status=status.HTTP_400_BAD_REQUEST)
        return comment
    
    def post(self,request,thread_id,comment_id):
        comment = self._get_comment(thread_id, comment_id)
        return self._upVoteComment(request, comment)
    
    def _upVoteComment(self, request, comment):
        user = request.user
        if user.usuario not in comment.upvotes.all():
            if user.usuario in comment.downvotes.all():
                comment.downvotes.remove(user.usuario)
            comment.upvotes.add(user.usuario)
        else:
            comment.upvotes.remove(user.usuario)
        serializer = self.get_serializer(comment,context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

class voteDownComment(generics.GenericAPIView):
    serializer_class = CommentSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            self.permission_classes = [IsAuthenticated,]
        return super(voteDownComment, self).get_permissions()

    def _get_comment(self, thread_id, comment_id):
        thread = get_object_or_404(Thread, pk=thread_id)
        comment = get_object_or_404(Comment, pk=comment_id)
        if comment.thread != thread:
            return Response("Comment does not belong to the thread", status=status.HTTP_400_BAD_REQUEST)
        return comment
    
    def post(self,request,thread_id,comment_id):
        comment = self._get_comment(thread_id, comment_id)
        return self._downVoteComment(request, comment)
    
    def _downVoteComment(self, request, comment):
        user = request.user
        if user.usuario not in comment.downvotes.all():
            if user.usuario not in comment.upvotes.all():
                comment.upvotes.remove(user.usuario)
            comment.downvotes.add(user.usuario)
        else:
            comment.downvotes.remove(user.usuario)
        serializer = self.get_serializer(comment,context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

class boostComment(generics.GenericAPIView):
    serializer_class = CommentSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            self.permission_classes = [IsAuthenticated,]
        return super(boostComment, self).get_permissions()

    def _get_comment(self, thread_id, comment_id):
        thread = get_object_or_404(Thread, pk=thread_id)
        comment = get_object_or_404(Comment, pk=comment_id)
        if comment.thread != thread:
            return Response("Comment does not belong to the thread", status=status.HTTP_400_BAD_REQUEST)
        return comment
    
    def post(self,request,thread_id,comment_id):
        comment = self._get_comment(thread_id, comment_id)
        return self._boostComment(request, comment)
    
    def _boostComment(self, request, comment):
        user = request.user
        if user.usuario not in comment.impulsos.all():
            comment.impulsos.add(user.usuario)
        else:
            comment.impulsos.remove(user.usuario)
        serializer = self.get_serializer(comment,context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

class magazinesListView(generics.ListCreateAPIView):
    serializer_class = MagazineSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            self.permission_classes = [IsAuthenticated,]
        else:
            self.permission_classes = [AllowAny,]
        return super(magazinesListView, self).get_permissions()

    def get_queryset(self):
        order = self.request.query_params.get('order', None)
        magazines = Magazine.objects.all()
        if order == "threads":
            magazines = magazines.annotate(threads_count=Count('threads')).order_by('-threads_count')
        elif order == "comments":
            magazines = magazines.annotate(comment_count=Count('threads__comments')).order_by('-comment_count')
        else:
            magazines = magazines.annotate(subscriber_count=Count('subscribers')).order_by('-subscriber_count')
        return magazines

    def post(self,request):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class viewMagazine(generics.GenericAPIView):
    serializer_class = MagazineSerializer

    def get_permissions(self):
        self.permission_classes = [AllowAny,]
        return super(viewMagazine, self).get_permissions()
    
    def get(self,request,magazine_name):
        magazine = get_object_or_404(Magazine,name=magazine_name)
        serializer = MagazineSerializer(magazine, context={'request': request})
        return Response(serializer.data)

class listThreadsMagazine(generics.ListAPIView):
    serializer_class = ThreadSerializer

    def get_permissions(self):
        self.permission_classes = [AllowAny,]
        return super(listThreadsMagazine, self).get_permissions()

    def get_queryset(self):
        magazine_name = self.kwargs.get('magazine_name')
        magazine = get_object_or_404(Magazine,name=magazine_name)
        threads = Thread.objects.annotate(
            comments_count=Count('comments'),
            upvotes_count=Count('upvotes'),
            downvotes_count=Count('downvotes')
        ).annotate(
            difference=F('upvotes_count') - F('downvotes_count')
        ).filter(magazine=magazine)
        
        #?filter_by=newest&link_filter=threads

        filter_by = self.request.query_params.get('filter_by')
        if filter_by == 'newest':
            threads = threads.order_by('-created')
        elif filter_by == 'commented':
            threads = threads.order_by('-comments_count')
        elif filter_by == 'top':
            threads = threads.order_by('-difference')

        link_filter = self.request.query_params.get('link_filter')
        if link_filter == 'links':
            threads = threads.exclude(url=None)
        elif link_filter == 'threads':
            threads = threads.filter(url=None)
            
        if not filter_by and not link_filter:
            threads = threads.order_by('-difference')
        return threads

class magazineSubscribe(generics.GenericAPIView):
    serializer_class = MagazineSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            self.permission_classes = [IsAuthenticated,]
        return super(magazineSubscribe, self).get_permissions()

    def post(self,request,magazine_name):
        magazine = get_object_or_404(Magazine,name=magazine_name)
        user = request.user
        if not user.usuario.subscriptions.filter(name = magazine.name):
            user.usuario.subscriptions.add(magazine)
        else:
            user.usuario.subscriptions.remove(magazine)
        serializer = self.get_serializer(magazine,context={'request': request})
        return Response(serializer.data,status=status.HTTP_200_OK)

# Entrega 1
def logout_view(request):
    logout(request)
    return redirect('/')

@login_required(login_url='/login/')
def SearchView(request):
    '''Vista para la búsqueda de threads'''
    now = timezone.now()
    query = request.GET.get('q', '')
    threads = None
    magazine_names = None
    filter_by = request.GET.get('filter_by')
    link_filter = request.GET.get('link_filter')
    if filter_by == None: filter_by = 'destacado'

    if query:

        threads = Thread.objects.filter(Q(title__icontains=query) | Q(body__icontains=query))
        magazine_ids = threads.values_list('magazine_id', flat=True).distinct()
        magazine_names = Magazine.objects.filter(id__in=magazine_ids).values('id', 'name')

    if filter_by == 'newest':
        threads = threads.order_by('-created')
    elif filter_by == 'comentado':
        threads = threads.annotate(num_comments=Count('comments')).order_by('-num_comments')
    elif filter_by == 'destacado':
        threads = threads.annotate(upvotes_count=Count('upvotes'), downvotes_count=Count('downvotes')).annotate(difference=F('upvotes_count') - F('downvotes_count')).order_by('-difference')

    if link_filter == 'links':
        threads = threads.exclude(url=None)
    elif link_filter == 'threads':
        threads = threads.filter(Q(url='') | Q(url=None))

    context = {
        'threads': threads,
        'magazine_names': magazine_names,
        'now': now,
        'query': query,
        'filter_by': filter_by,
        'link_filter': link_filter
    }

    if request.method == 'POST' and request.user.is_authenticated:
        if 'thread_id' in request.POST:
            thread_id = request.POST['thread_id']
            thread = Thread.objects.get(pk=thread_id)
        if request.method == 'POST' and request.user.is_authenticated:
            if 'thread_id' in request.POST:
                thread_id = request.POST['thread_id']
                thread = Thread.objects.get(pk=thread_id)
                handle_thread_vote(request, thread)
                return HttpResponseRedirect(f'/search?q={query}')
        
    return render(request, "search.html", context)


def LoginView(request):
    '''Esto es la página de login'''
    return render(request, "login.html")

def RegisterView(request):
    '''Esto es la página de registro'''
    return render(request, "register.html")

def logout_view(request):
    '''Esto es la página de logout'''
    logout(request)
    return redirect("/")

def IndexView(request):
    '''Esto es la página principal'''
    now = timezone.now()
    threads = Thread.objects.all()
    
    filter_by = request.GET.get('filter_by')
    link_filter = request.GET.get('link_filter')
    if filter_by == None: filter_by = 'destacado'

    if filter_by == 'newest':
        threads = threads.order_by('-created')
    elif filter_by == 'comentado':
        threads = threads.annotate(num_comments=Count('comments')).order_by('-num_comments')
    elif filter_by == 'destacado':
        threads = threads.annotate(upvotes_count=Count('upvotes'), downvotes_count=Count('downvotes')).annotate(difference=F('upvotes_count') - F('downvotes_count')).order_by('-difference')

    if link_filter == 'links':
        threads = threads.exclude(url=None)
    elif link_filter == 'threads':
        threads = threads.filter(Q(url='') | Q(url=None))

    magazine_ids = threads.values_list('magazine_id', flat=True).distinct()
    magazine_names = Magazine.objects.filter(id__in=magazine_ids).values('id', 'name')
    
    if request.method == 'POST' and request.user.is_authenticated:
        if 'thread_id' in request.POST:
            thread_id = request.POST['thread_id']
            thread = Thread.objects.get(pk=thread_id)
            handle_thread_vote(request, thread)
            return redirect('index')

    context = {
        'threads': threads,
        'magazine_names': magazine_names,
        'now': now,
        'filter_by': filter_by,
        'link_filter': link_filter,
    }
    
    return HttpResponse(render(request, 'list_threads.html', context))


@login_required(login_url='/login/')
def LinkFormView(request):
    if request.method == 'POST':
        now = timezone.now()
        form = LinkForm(request.POST)
        if form.is_valid():
            link = form.save(commit=False)  # No guarda el objeto en la base de datos todavía
            link.created_by = request.user.usuario  # Asigna el usuario autenticado al atributo created_by
            link.created = now
            link.save()  # Ahora guarda el objeto en la base de datos
            return redirect('index')
    else:
        form = LinkForm()

    return render(request,'create_link.html',{'form': form})

@login_required(login_url='/login/')  # Aplica el decorador login_required para requerir autenticación (sino redirige al login)
def NewThreadView(request):
    if request.method == 'POST':
        now = timezone.now()
        form = ThreadForm(request.POST)
        if form.is_valid():
            thread = form.save(commit=False)  # No guarda el objeto en la base de datos todavía
            thread.created_by = request.user.usuario  # Asigna el usuario autenticado al atributo created_by
            thread.created = now
            thread.save()  # Ahora guarda el objeto en la base de datos
            return redirect('index')
    else:
        form = ThreadForm()
    return render(request, 'new_thread.html', {'form': form})


@login_required(login_url='/login/')
def MagazineFormView(request):
    if request.method == 'POST':
        form = MagazineForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('list_magazines')
    else:
        form = MagazineForm()

    return render(request,'create_magazine.html',{'form': form})

def ThreadView(request, thread_id):
    thread = get_object_or_404(Thread, pk=thread_id)
    form = CommentForm()
    comments = get_comments(thread, request)
    now = timezone.now()
    reply_to_comment_id = get_action_comment_id(request,'reply_to')
    edit_comment_id = get_action_comment_id(request, 'edit')

    if request.method == 'POST' and request.user.is_authenticated:
        handle_post_request(request, thread, now)
        edit_comment_id = None
    return render(request, 'view_thread.html', {'edit': edit_comment_id,'thread': thread, 'comments': comments, 'form': form, 'form_edit': get_edit_comment_form(request, edit_comment_id), 'now': now, 'reply_to_comment_id': reply_to_comment_id, 'level': 0})

def get_comments(thread, request):
    comments = thread.comments.filter(parent__isnull=True).order_by('-created')
    order = request.GET.get('order', '-created')
    if order == '-upvotes_count':
        comments = comments.annotate(upvotes_count=Count('upvotes')).order_by('-upvotes_count')
    else:
        comments = comments.order_by(order)
    
    return comments

def get_action_comment_id(request, action):
    comment_id = request.GET.get(action)
    return get_int_comment_id(comment_id)

def get_int_comment_id(comment_id):
    try:
        return int(comment_id)
    except (ValueError, TypeError):
        return None
    
def get_edit_comment_form(request, edit_comment_id):
    if edit_comment_id is not None and request.user.is_authenticated:
        comment = get_object_or_404(Comment, pk=edit_comment_id)
        if request.user.usuario == comment.user:
            return CommentForm(instance=comment, initial={'comment': comment.comment})
    return None

def handle_post_request(request, thread, now):
    if 'new_comment_submit' in request.POST:
        handle_new_comment_submit(request, thread, now)
    elif 'new_reply_submit' in request.POST:
        handle_new_reply_submit(request, thread, now)
    elif 'edit_comment_submit' in request.POST:
        handle_edit_comment_submit(request, thread)
    elif 'delete_comment_id' in request.POST:
        handle_delete_comment(request)
    elif 'comment_id' in request.POST:
        handle_comment_vote(request)
    elif 'thread_id' in request.POST:
        handle_thread_vote(request, thread)

def handle_new_comment_submit(request, thread, now):
    form = CommentForm(request.POST)
    if form.is_valid():
        new_comment = form.save(commit=False)
        new_comment.thread = thread
        new_comment.user = request.user.usuario
        new_comment.created = now
        new_comment.save()
        return redirect('view_thread', thread_id=thread.id)

def handle_new_reply_submit(request, thread, now):
    form = CommentForm(request.POST)
    comment_id = request.POST.get('comment_id')
    comment = get_object_or_404(Comment, pk=comment_id)
    if form.is_valid():
        new_reply = form.save(commit=False)
        new_reply.thread = thread
        new_reply.user = request.user.usuario
        new_reply.created = now
        new_reply.parent = comment
        new_reply.save()
        return redirect('view_thread', thread_id=thread.id)

def handle_edit_comment_submit(request, thread):
    comment_id = request.POST.get('comment_id')
    comment = get_object_or_404(Comment, pk=comment_id)
    if request.user.usuario == comment.user:
        form = CommentForm(request.POST, instance=comment)
        if form.is_valid():
            form.save()
            return redirect('view_thread', thread_id=thread.id)

def handle_comment_vote(request):
    comment_id = request.POST.get('comment_id')
    comment = get_object_or_404(Comment, pk=comment_id)
    if 'vote_up' in request.POST:
        handle_vote_up(request, comment)
    elif 'vote_down' in request.POST:
        handle_vote_down(request, comment)
    elif 'vote_impulsar' in request.POST:
        handle_impulse(request, comment)

def handle_thread_vote(request, thread):
    if 'vote_up' in request.POST:
        handle_vote_up(request, thread)
    elif 'vote_down' in request.POST:
        handle_vote_down(request, thread)
    elif 'vote_impulsar' in request.POST:
        handle_impulse(request, thread)

def handle_vote_up(request, obj):
    if request.user.usuario not in obj.upvotes.all():
        obj.upvotes.add(request.user.usuario)
        if request.user.usuario in obj.downvotes.all():
            obj.downvotes.remove(request.user.usuario)
    else:
        obj.upvotes.remove(request.user.usuario)
    obj.save()

def handle_impulse(request, obj):
    if request.user.usuario not in obj.impulsos.all():
        obj.impulsos.add(request.user.usuario)
    else:
        obj.impulsos.remove(request.user.usuario)
    obj.save()

def handle_vote_down(request, obj):
    if request.user.usuario not in obj.downvotes.all():
        obj.downvotes.add(request.user.usuario)
        if request.user.usuario in obj.upvotes.all():
            obj.upvotes.remove(request.user.usuario)
    else:
        obj.downvotes.remove(request.user.usuario)
    obj.save()

def handle_delete_comment(request):
    comment_id = request.POST.get('comment_id')
    comment = get_object_or_404(Comment, pk=comment_id)
    if request.user.is_authenticated and request.user.usuario == comment.user:
        comment.delete()

def MagazineListView(request):
    order = request.GET.get('order')
    magazines = Magazine.objects.all()
    if(order == None): order = "subscribers"
    if order == "threads":
        magazines = magazines.annotate(threads_count=Count('threads')).order_by('-threads_count')
    elif order == "comments":
        magazines = magazines.annotate(comment_count=Count('threads__comments')).order_by('-comment_count')
    else:
        magazines = magazines.annotate(subscriber_count=Count('subscribers')).order_by('-subscriber_count')
    magazine_sub = []
    for magazine in magazines:
        is_subscribed = magazine.is_subscribed(request.user) if request.user.is_authenticated else False
        magazine_sub.append((magazine, is_subscribed))

    return render(request, 'list_magazines.html', {'magazines': magazines, 'magazine_sub': magazine_sub, "order": order})

def MagazineView(request, magazine_name):
    magazine = get_object_or_404(Magazine, name=magazine_name)
    if request.user.is_authenticated: is_subscribed = magazine.is_subscribed(request.user)
    else: is_subscribed = False
    now = timezone.now()
    threads = Thread.objects.filter(magazine=magazine)
    
    filter_by = request.GET.get('filter_by')
    link_filter = request.GET.get('link_filter') 

    if filter_by == 'newest':
        threads = threads.order_by('-created')
    elif filter_by == 'comentado':
        threads = threads.annotate(num_comments=Count('comments')).order_by('-num_comments')
    elif filter_by == 'destacado':
        threads = threads.annotate(upvotes_count=Count('upvotes'), downvotes_count=Count('downvotes')).annotate(difference=F('upvotes_count') - F('downvotes_count')).order_by('-difference')

    if link_filter == 'links':
        threads = threads.exclude(url=None)
    elif link_filter == 'threads':
        threads = threads.filter(Q(url='') | Q(url=None))

    magazine_ids = threads.values_list('magazine_id', flat=True).distinct()
    magazine_names = Magazine.objects.filter(id__in=magazine_ids).values('id', 'name')
    
    context = {
        'threads': threads,
        'magazine': magazine,
        'is_subscribed':is_subscribed,
        'now': now,
        'filter_by': filter_by,
        'link_filter': link_filter,
        'magazine_names': None
    }
    if request.method == 'POST' and request.user.is_authenticated:
        if 'thread_id' in request.POST:
            thread_id = request.POST['thread_id']
            thread = Thread.objects.get(pk=thread_id)
            handle_thread_vote(request, thread)
            return redirect('view_magazine',magazine.name)
    
    return HttpResponse(render(request,'view_magazine.html',context))
    
@login_required(login_url='/login/')
def MagazineSubscribe(request, magazine_name):
    magazine = Magazine.objects.get(name=magazine_name)
    user = request.user
    if magazine in user.usuario.subscriptions.all():
        if request.method == 'POST':
            user.usuario.subscriptions.remove(magazine)
            return redirect(request.META.get('HTTP_REFERER', '/'))
    else:
        if request.method == 'POST':
            user.usuario.subscriptions.add(magazine)
            return redirect(request.META.get('HTTP_REFERER', '/'))

def UserProfileView(request, username):
    
    #Intenta obtenir el perfil basat en el username
    user_profile = get_object_or_404(User, username=username)
    option = request.GET.get('option')
    filter_by = request.GET.get('filter_by')
    link_filter = request.GET.get('link_filter') 
    if filter_by == None: filter_by = "destacado"
    if link_filter == None: link_filter = "all"
    if(option == None): option = 'threads'
    #Comprova si l'usuari loguejat és el mateix que el perfil
    is_own_profile = request.user.is_authenticated and (request.user == user_profile)
    
    usuari_consultat = user_profile.usuario
    count_comentaris = usuari_consultat.comments.count()
    count_threads = usuari_consultat.threads.count()
    count_boosted = usuari_consultat.impulse.count()
    if option == "threads" :
        threads = Thread.objects.filter(created_by=user_profile.usuario)
        if filter_by == 'newest':
            threads = threads.order_by('-created')
        elif filter_by == 'comentado':
            threads = threads.annotate(num_comments=Count('comments')).order_by('-num_comments')
        elif filter_by == 'destacado':
            threads = threads.annotate(upvotes_count=Count('upvotes'), downvotes_count=Count('downvotes')).annotate(difference=F('upvotes_count') - F('downvotes_count')).order_by('-difference')

        if link_filter == 'links':
            threads = threads.exclude(url=None)
        elif link_filter == 'threads':
            threads = threads.filter(Q(url='') | Q(url=None))
        
        now = timezone.now()
        magazine_ids = threads.values_list('magazine_id', flat=True).distinct()
        magazine_names = Magazine.objects.filter(id__in=magazine_ids).values('id', 'name')
    
        context = {
            'user_profile': user_profile,
            'threads': threads,
            'magazine_names': magazine_names,
            'now': now,
            'count_comentaris': count_comentaris,
            'count_threads': count_threads,
            'is_own_profile': is_own_profile,
            'count_boosted': count_boosted,
            'option' : option,
            'filter_by': filter_by,
            'link_filter': link_filter,
        }
        if request.method == 'POST' and request.user.is_authenticated:
            if 'thread_id' in request.POST:
                thread_id = request.POST['thread_id']
                thread = Thread.objects.get(pk=thread_id)
                handle_thread_vote(request, thread)
                url = reverse('view_user_profile', kwargs={'username': user_profile.username})
                url += f'?option={option}&filter_by={filter_by}&link_filter={link_filter}'
                return redirect(url)
        return render(request, "user_profile.html", context)
    elif option == "boosts": 
        threads = Thread.objects.filter(impulsos=user_profile.usuario)
        if filter_by == 'newest':
            threads = threads.order_by('-created')
        elif filter_by == 'comentado':
            threads = threads.annotate(num_comments=Count('comments')).order_by('-num_comments')
        elif filter_by == 'destacado':
            threads = threads.annotate(upvotes_count=Count('upvotes'), downvotes_count=Count('downvotes')).annotate(difference=F('upvotes_count') - F('downvotes_count')).order_by('-difference')

        if link_filter == 'links':
            threads = threads.exclude(url=None)
        elif link_filter == 'threads':
            threads = threads.filter(Q(url='') | Q(url=None))

        now = timezone.now()

        magazine_ids = threads.values_list('magazine_id', flat=True).distinct()
        magazine_names = Magazine.objects.filter(id__in=magazine_ids).values('id', 'name')
    
        context = {
            'user_profile': user_profile,
            'threads': threads,
            'magazine_names': magazine_names,
            'now': now,
            'count_comentaris': count_comentaris,
            'count_threads': count_threads,
            'is_own_profile': is_own_profile,
            'count_boosted': count_boosted,
            'option' : option,
            'filter_by': filter_by,
            'link_filter': link_filter,

        }
        if request.method == 'POST' and request.user.is_authenticated:
            if 'thread_id' in request.POST:
                thread_id = request.POST['thread_id']
                thread = Thread.objects.get(pk=thread_id)
                handle_thread_vote(request, thread)
                url = reverse('view_user_profile', kwargs={'username': user_profile.username})
                url += f'?option={option}&filter_by={filter_by}&link_filter={link_filter}'
                return redirect(url)
        return render(request, "user_profile.html", context)
    else:
        now = timezone.now()
        #comments = user_profile.usuario.comments.all()
        comments = get_comments_User(request, user_profile.usuario)
        form = CommentForm()
        reply_to_comment_id = get_action_comment_id(request,'reply_to')
        edit_comment_id = get_action_comment_id(request, 'edit')
        
        context = {
            'user_profile': user_profile,
            'comments': comments,
            'level': 0,
            'now': now,
            'count_comentaris': count_comentaris,
            'count_threads': count_threads,
            'is_own_profile': is_own_profile,
            'count_boosted': count_boosted,
            'option' : option,
            'form_edit': get_edit_comment_form(request, edit_comment_id),
            'reply_to_comment_id': reply_to_comment_id,
            'form': form
        }
        
        if request.method == 'POST' and request.user.is_authenticated:
            comentari = None
            comentari_id = request.POST.get('comment_id')
            
            if comentari_id != None : comentari = get_object_or_404(Comment, pk=comentari_id)
            elif reply_to_comment_id != None : comentari = context['comments'].get(id=reply_to_comment_id)
            
            elif edit_comment_id != None : comentari = context['comments'].get(id=edit_comment_id) 
                
            hilo = comentari.thread
            handle_post_request(request, hilo, now)
            url = reverse('view_user_profile', kwargs={'username': user_profile.username})
            url += f'?option={option}'
            return redirect(url)
        return render(request, "user_profile.html", context)

def get_comments_User(request, usuario):
    comments = comments = Comment.objects.filter(Q(user=usuario, parent__isnull=True) |  # Comentarios principales del usuario
    Q(user=usuario, parent__isnull=False) & ~Q(parent__user=usuario)  # Respuestas a comentarios de otros usuarios
    ).order_by('-created')
    order = request.GET.get('order', '-created')
    if order == '-upvotes_count':
        comments = comments.annotate(upvotes_count=Count('upvotes')).order_by('-upvotes_count')
    else:
        comments = comments.order_by(order)
    
    return comments

@login_required(login_url='/login/')
def ProfileSettingsView(request):
    if request.method == 'POST':
        user_form = UserForm(request.POST, instance=request.user)
        usuario_form = UsuarioForm(request.POST, request.FILES, instance=request.user.usuario)
    
        if user_form.is_valid() and usuario_form.is_valid():
            user_form.save()
            usuario_form.save()
            messages.success(request, 'Your profile was successfully updated!')
            return redirect('/settings/profile/')
        
    else:
        user_form = UserForm(instance=request.user)
        usuario_form = UsuarioForm(instance=request.user.usuario)
    
    context = {
        'user_form': user_form,
        'usuario_form': usuario_form
    }
    
    return render(request, "profile_setting.html", context)

@login_required(login_url='/login/')
def EditThreadView(request,thread_id):
    thread = get_object_or_404(Thread, id=thread_id)
    if request.user.is_authenticated and request.user.usuario == thread.created_by:
        if request.method == 'POST':
            now = timezone.now()
            form = ThreadForm(request.POST,instance=thread)
            if form.is_valid():
                thread = form.save(commit=False)
                thread.created_by = request.user.usuario
                thread.created = now
                thread.save()
                return redirect('view_thread',thread_id)
        else:
            now = timezone.now()
            form = ThreadForm(instance=thread)
            context = {
                'thread': thread,
                'now': now,
                'form': form
            }
            return HttpResponse(render(request, "edit_thread.html", context))
    return redirect(request.META.get('HTTP_REFERER', '/'))

@login_required(login_url='/login/')
def DeleteThread(request,thread_id):
    thread = get_object_or_404(Thread, id=thread_id)
    if request.user.is_authenticated and request.user.usuario == thread.created_by:
        if request.method == 'POST':
                if request.user.is_authenticated and request.user.usuario == thread.created_by:
                    thread.delete()
                    if '/thread/' in request.META.get('HTTP_REFERER', ''):
                        return redirect('index')
                    else:
                        return redirect(request.META.get('HTTP_REFERER', '/'))

    return redirect(request.META.get('HTTP_REFERER', '/'))
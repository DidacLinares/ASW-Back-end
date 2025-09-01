from django.urls import path
from AppASW import views

urlpatterns = [
    path('users/<str:username>/', views.UserProfile.as_view()),
    path('users/<str:username>/threads/', views.UserThreadsListView.as_view()),
    path('users/<str:username>/comments/', views.UserCommentsListView.as_view()),
    path('users/<str:username>/boosts/', views.UserBoostListView.as_view()),
    path('users/<str:username>/num/', views.UserNumtListView.as_view()),
    path('users-token/', views.UserAndTokenView.as_view()),
    path('user-downvotes/', views.UserDownVotes.as_view()),
    path('user-upvotes/', views.UserUpVotes.as_view()),

    path('threads/', views.ListThreadsView.as_view()),
    path('search/', views.SearchThreadsView.as_view()),
    path('threads/<int:thread_id>/', views.ViewThread.as_view()),
    path('threads/<int:thread_id>/upvote/', views.UpvoteThread.as_view()),
    path('threads/<int:thread_id>/downvote/', views.DownVoteThread.as_view()),
    path('threads/<int:thread_id>/boost/', views.BoostThread.as_view()),

    path('threads/<int:thread_id>/comments/', views.commentsThread.as_view()),
    path('threads/<int:thread_id>/comments/<int:comment_id>', views.commentActions.as_view()),
    path('threads/<int:thread_id>/comments/<int:comment_id>/upvote', views.voteUpComment.as_view()),
    path('threads/<int:thread_id>/comments/<int:comment_id>/downvote', views.voteDownComment.as_view()),
    path('threads/<int:thread_id>/comments/<int:comment_id>/boost', views.boostComment.as_view()),

    path('magazines/', views.magazinesListView.as_view()),
    path('magazines/<str:magazine_name>/', views.viewMagazine.as_view()),
    path('magazines/<str:magazine_name>/threads', views.listThreadsMagazine.as_view()),
    path('magazines/<str:magazine_name>/subscribe', views.magazineSubscribe.as_view()),
]
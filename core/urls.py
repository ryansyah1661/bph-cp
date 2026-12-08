from django.urls import path, include
from django.contrib.auth import views as auth_views
from core import views

urlpatterns = [
    # ROUTING FRONTEND WEBSITE (Halaman Utama Pengunjung)
    path('', views.homepage, name='homepage'),
    path('about/', views.about_view, name='about'),
    path('services/', views.services_view, name='services'),
    path('experience/', views.experience_view, name='experience'),
    path('publications/', views.gallery_view, name='publications'),
    path('contact/', views.contact_view, name='contact'),
    path('stories/', views.story_view, name='stories'),

    # ROUTING FRONTEND HALAMAN DETAIL (Versi Pengunjung)
    path('articles/detail/<slug:slug>/', views.detail_articles_view, name='detail-articles'),
    path('programs/detail/<slug:slug>/', views.detail_program_view, name='detail-program'),
    path('experience/detail/<slug:slug>/', views.detail_experience_view, name='detail-experience'),
    path('services/detail/<slug:slug>/', views.detail_services_view, name='detail-services'),
    path('services/sub/<slug:slug>/', views.subservice_detail_view, name='subservice-detail'),
    path('story/detail/<slug:slug>/', views.detail_story_view, name='detail-story'),

    # =========================================================================
    # URL ROUTING BACKEND CUSTOM ADMIN PANEL
    # =========================================================================
    path('be/', views.custom_dashboard, name='custom_dashboard'),

    # URL ROUTING UNTUK LOGIN & LOGOUT ADMIN
    path('be/login/', views.CustomAdminLoginView.as_view(template_name='core/custom_admin/login.html'), name='admin_login'),
    path('be/logout/', auth_views.LogoutView.as_view(next_page='admin_login'), name='admin_logout'),

    # URL ROUTING CRUD USER
    path('be/users/', views.UserListView.as_view(), name='user_list'),
    path('be/users/add/', views.UserCreateView.as_view(), name='user_create'),
    path('be/users/<int:pk>/edit/', views.UserUpdateView.as_view(), name='user_update'),
    path('be/users/<int:pk>/delete/', views.user_delete_view, name='user_delete'),

    # URL ROUTING EDIT PROFILE
    path('be/profile/edit/', views.user_edit_profile, name='user_edit_profile'),

    # URL ROUTING CRUD ARTIKEL
    path('be/articles/', views.ArticleListView.as_view(), name='article_list'),
    path('be/articles/add/', views.ArticleCreateView.as_view(), name='article_create'),
    path('be/articles/<int:pk>/edit/', views.ArticleUpdateView.as_view(), name='article_update'),
    path('be/articles/<int:pk>/delete/', views.article_delete_view, name='article_delete'),

    # URL ROUTING UPLOAD GAMBAR QUILL EDITOR
    path('be/quill/upload-image/', views.quill_image_upload, name='quill_image_upload'),

    # URL ROUTING CRUD PROYEK / EXPERIENCES
    path('be/experiences/', views.ProjectListView.as_view(), name='project_list'),
    path('be/experiences/add/', views.ProjectCreateView.as_view(), name='project_create'),
    path('be/experiences/<int:pk>/edit/', views.ProjectUpdateView.as_view(), name='project_update'),
    path('be/experiences/<int:pk>/delete/', views.project_delete_view, name='project_delete'),

    # URL ROUTING CRUD CERITA LAPANGAN
    path('be/stories/', views.StoryListView.as_view(), name='story_list'),
    path('be/stories/add/', views.StoryCreateView.as_view(), name='story_create'),
    path('be/stories/<int:pk>/edit/', views.StoryUpdateView.as_view(), name='story_update'),
    path('be/stories/<int:pk>/delete/', views.story_delete_view, name='story_delete'),

    # URL ROUTING CRUD GROUP KLIEN (Perusahaan Utama)
    path('be/client-groups/', views.ClientGroupListView.as_view(), name='client_group_list'),
    path('be/client-groups/add/', views.ClientGroupCreateView.as_view(), name='client_group_create'),
    path('be/client-groups/<int:pk>/edit/', views.ClientGroupUpdateView.as_view(), name='client_group_update'),
    path('be/client-groups/<int:pk>/delete/', views.client_group_delete_view, name='client_group_delete'),
    path('be/client-groups/quick-add/', views.quick_add_client_group_view, name='quick_add_client_group'),

    # URL ROUTING CRUD KLIEN (Anak Perusahaan)
    path('be/clients/', views.ClientListView.as_view(), name='client_list'),
    path('be/clients/add/', views.ClientCreateView.as_view(), name='client_create'),
    path('be/clients/quick-add/', views.quick_add_client_view, name='quick_add_client'),
    path('be/clients/<int:pk>/edit/', views.ClientUpdateView.as_view(), name='client_update'),
    path('be/clients/<int:pk>/delete/', views.client_delete_view, name='client_delete'),

    # URL ROUTING CRUD LAYANAN (SERVICES)
    path('be/services-panel/', views.ServiceListView.as_view(), name='service_list'),
    path('be/services-panel/add/', views.ServiceCreateView.as_view(), name='service_create'),
    path('be/services-panel/<int:pk>/edit/', views.ServiceUpdateView.as_view(), name='service_update'),
    path('be/services-panel/<int:pk>/delete/', views.service_delete_view, name='service_delete'),

    # URL ROUTING CRUD LOKASI WILAYAH
    path('be/locations/', views.LocationListView.as_view(), name='location_list'),
    path('be/locations/add/', views.LocationCreateView.as_view(), name='location_create'),
    path('be/locations/<int:pk>/edit/', views.LocationUpdateView.as_view(), name='location_update'),
    path('be/locations/<int:pk>/delete/', views.location_delete_view, name='location_delete'),

    # URL ROUTING CRUD KATEGORI
    path('be/categories/', views.CategoryListView.as_view(), name='category_list'),
    path('be/categories/add/', views.CategoryCreateView.as_view(), name='category_create'),
    path('be/categories/<int:pk>/edit/', views.CategoryUpdateView.as_view(), name='category_update'),
    path('be/categories/<int:pk>/delete/', views.category_delete_view, name='category_delete'),

    # URL ROUTING CRUD DOKUMEN (MODUL)
    path('be/documents/', views.DocumentListView.as_view(), name='document_list'),
    path('be/documents/add/', views.DocumentCreateView.as_view(), name='document_create'),
    path('be/documents/<int:pk>/edit/', views.DocumentUpdateView.as_view(), name='document_update'),
    path('be/documents/<int:pk>/delete/', views.document_delete_view, name='document_delete'),

    # URL ROUTING CRUD PESAN KONTAK
    path('be/messages/', views.ContactListView.as_view(), name='contact_list'),
    path('be/messages/<int:pk>/delete/', views.contact_delete_view, name='contact_delete'),
    path('be/messages/<int:pk>/read/', views.mark_message_as_read, name='mark_message_as_read'),

    # URL ROUTING ASSET MEDIA & GALERI DOKUMENTASI
    path('be/gallery/', views.GalleryListView.as_view(), name='gallery_admin_list'),
    path('be/gallery/add/', views.GalleryCreateView.as_view(), name='gallery_admin_create'),
    path('be/gallery/<int:pk>/edit/', views.GalleryUpdateView.as_view(), name='gallery_admin_update'),
    path('be/gallery/<int:pk>/delete/', views.gallery_delete_view, name='gallery_admin_delete'),
    path('be/api/media-assets/', views.media_assets_api, name='media_assets_api'),
    path('be/folders/quick-add/', views.quick_add_folder_view, name='quick_add_folder'),

    # URL ROUTING CRUD FOLDER GALERI DOKUMENTASI
    path('be/folders/', views.FolderListView.as_view(), name='folder_list'),
    path('be/folders/add/', views.FolderCreateView.as_view(), name='folder_create'),
    path('be/folders/<int:pk>/edit/', views.FolderUpdateView.as_view(), name='folder_update'),
    path('be/folders/<int:pk>/delete/', views.folder_delete_view, name='folder_delete'),

    # URL ROUTING CRUD TIM AHLI KAMI (TEAM)
    path('be/team/', views.TeamListView.as_view(), name='team_list'),
    path('be/team/add/', views.TeamCreateView.as_view(), name='team_create'),
    path('be/team/<int:pk>/edit/', views.TeamUpdateView.as_view(), name='team_update'),
    path('be/team/<int:pk>/delete/', views.team_delete_view, name='team_delete'),

    # URL ROUTING CRUD INFOGRAFIS
    path('be/infografis/', views.InfografisListView.as_view(), name='infografis_list'),
    path('be/infografis/add/', views.InfografisCreateView.as_view(), name='infografis_create'),
    path('be/infografis/<int:pk>/edit/', views.InfografisUpdateView.as_view(), name='infografis_update'),
    path('be/infografis/<int:pk>/delete/', views.infografis_delete_view, name='infografis_delete'),

    # URL ROUTING CRUD VIDEO KEGIATAN
    path('be/video/', views.VideoListView.as_view(), name='video_list'),
    path('be/video/add/', views.VideoCreateView.as_view(), name='video_create'),
    path('be/video/<int:pk>/edit/', views.VideoUpdateView.as_view(), name='video_update'),
    path('be/video/<int:pk>/delete/', views.video_delete_view, name='video_delete'),

    # URL ROUTING API PROVINCES GEOJSON UNTUK PETA
    path('api/provinces-geojson/', views.provinces_geojson_api, name='provinces_geojson'),
    path('api/kabkot-geojson/', views.kabkot_geojson_api, name='kabkot_geojson'),

    # =========================================================================
    # ALUR SISTEM LUPA PASSWORD (AUTHENTICATION FLOW)
    # =========================================================================
    path('password-reset/', 
         auth_views.PasswordResetView.as_view(
             template_name='core/registration/password_reset_form.html',
             html_email_template_name='core/registration/password_reset_email.html'
         ), 
         name='password_reset'),
         
    path('password-reset/done/', 
         auth_views.PasswordResetDoneView.as_view(template_name='core/registration/password_reset_done.html'), 
         name='password_reset_done'),
         
    path('password-reset-confirm/<uidb64>/<token>/', 
         views.CustomPasswordResetConfirmView.as_view(template_name='core/registration/password_reset_confirm.html'), 
         name='password_reset_confirm'),
         
    path('password-reset-complete/', 
         auth_views.PasswordResetCompleteView.as_view(template_name='core/registration/password_reset_complete.html'), 
         name='password_reset_complete'),

    # Programs Admin
    path('be/programs/', views.ProgramListView.as_view(), name='program_list'),
    path('be/programs/add/', views.ProgramCreateView.as_view(), name='program_create'),
    path('be/programs/<int:pk>/edit/', views.ProgramUpdateView.as_view(), name='program_update'),
    path('be/programs/<int:pk>/delete/', views.program_delete_view, name='program_delete'),
]

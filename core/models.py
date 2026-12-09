from django.db import models
from django.utils.text import slugify
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

import os
import io
import hmac
import base64
import hashlib
import logging
from PIL import Image
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

logger = logging.getLogger(__name__)


def _derive_password_keys():
    secret = settings.SECRET_KEY.encode('utf-8')
    enc_key = hashlib.sha256(secret + b':bph_pwd_enc').digest()
    mac_key = hashlib.sha256(secret + b':bph_pwd_mac').digest()
    return enc_key, mac_key


def _xor_keystream(data: bytes, enc_key: bytes, nonce: bytes) -> bytes:
    output = bytearray(len(data))
    offset = 0
    counter = 0
    while offset < len(data):
        block = hashlib.sha256(enc_key + nonce + counter.to_bytes(4, 'big')).digest()
        chunk = data[offset:offset + len(block)]
        for i, b in enumerate(chunk):
            output[offset + i] = b ^ block[i]
        offset += len(chunk)
        counter += 1
    return bytes(output)


def encrypt_password(raw_password: str) -> str:
    """Encrypt a plaintext password symmetrically using SECRET_KEY."""
    if not raw_password:
        return ''
    enc_key, mac_key = _derive_password_keys()
    nonce = os.urandom(16)
    ciphertext = _xor_keystream(raw_password.encode('utf-8'), enc_key, nonce)
    mac = hmac.new(mac_key, nonce + ciphertext, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + mac + ciphertext).decode('ascii')


def decrypt_password(token: str):
    """Decrypt a stored password token; returns None if empty or invalid."""
    if not token:
        return None
    try:
        raw = base64.urlsafe_b64decode(token.encode('ascii'))
        if len(raw) < 48:
            return None
        nonce, mac, ciphertext = raw[:16], raw[16:48], raw[48:]
        enc_key, mac_key = _derive_password_keys()
        expected_mac = hmac.new(mac_key, nonce + ciphertext, hashlib.sha256).digest()
        if not hmac.compare_digest(mac, expected_mac):
            return None
        return _xor_keystream(ciphertext, enc_key, nonce).decode('utf-8')
    except Exception:
        return None

def convert_image_to_webp(image_field, target_folder='articles', quality=85, max_dimension=2400):
    """
    Otomatis konversi file gambar ke format WebP berkualitas tinggi & ringan.
    Menghasilkan file .webp di storage dan mengupdate referensi field.
    """
    if not image_field or not image_field.name:
        return False
    
    name = image_field.name
    ext = os.path.splitext(name)[1].lower()
    if ext == '.webp':
        return False
        
    try:
        # Buka stream gambar
        if hasattr(image_field, 'file') and image_field.file:
            image_field.file.seek(0)
            img = Image.open(image_field.file)
        else:
            with default_storage.open(name, 'rb') as f:
                img = Image.open(f)
                
        # Pertahankan transparansi bila RGBA/LA atau palet transparan
        if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
            pass
        elif img.mode != 'RGB':
            img = img.convert('RGB')
            
        # Optimasi dimensi untuk web (maksimal 2400px) agar konversi cepat & hemat penyimpanan
        if max_dimension and (img.width > max_dimension or img.height > max_dimension):
            img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

        out_io = io.BytesIO()
        img.save(out_io, format='WEBP', quality=quality, method=4)
        out_io.seek(0)
        
        base_name = os.path.splitext(os.path.basename(name))[0]
        new_path = f"{target_folder}/{base_name}.webp"
        
        # Simpan file webp baru ke storage
        saved_path = default_storage.save(new_path, ContentFile(out_io.getvalue()))
        image_field.name = saved_path
        return True
    except Exception as e:
        logger.warning(f"Gagal mengonversi {name} ke WebP: {e}")
        return False

# === 1. TABEL MASTER KATEGORI ===
class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nama Kategori")
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    short_description = models.TextField(blank=True, verbose_name="Deskripsi Singkat")
    description = models.TextField(blank=True, verbose_name="Deskripsi Lengkap")

    class Meta:
        verbose_name_plural = "Kategori"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
    
# === 1b. TABEL FOLDER / ALBUM DOKUMENTASI ===
class Folder(models.Model):
    nama = models.CharField(max_length=255, verbose_name="Nama Folder / Album")
    tahun = models.IntegerField(verbose_name="Tahun Dokumentasi")
    kategori = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='folders', verbose_name="Kategori Filter")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Folder / Album Galeri"
        ordering = ['-tahun', '-id']

    def __str__(self):
        return f"{self.nama} ({self.tahun})"
    
# === 2. TABEL LAYANAN (Services) ===
class Service(models.Model):
    PORTFOLIO_CHOICES = [
        ('NRM', 'Natural Resources Management (NRM)'),
        ('NRU', 'Natural Resources Understanding (NRU)'),
    ]

    title = models.CharField(max_length=200, verbose_name="Nama Layanan")
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    portfolio = models.CharField(max_length=3, choices=PORTFOLIO_CHOICES, default='NRM', blank=True, null=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Nama icon Material Symbols, misal: 'forest', 'travel_explore'", verbose_name="Nama Icon Kartu")
    thumbnail = models.ImageField(upload_to='services/thumbs/', blank=True, verbose_name="Foto Kartu Layanan")
    bg_image = models.ImageField(upload_to='services/banners/', blank=True, verbose_name="Foto Banner Atas")
    
    approach = models.TextField(verbose_name="Detail Deskripsi Cakupan Kerja")
    categories = models.ManyToManyField(Category, blank=True, related_name='services')

    class Meta:
        verbose_name_plural = "Layanan (Services)"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title
    
# === 3. TABEL TAHAPAN PELAKSANAAN LAYANAN (Service Steps) ===
class ServiceStep(models.Model):
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='steps', verbose_name="Untuk Layanan")
    icon = models.CharField(max_length=50, help_text="Nama icon Material Symbols, misal: 'forest', 'ecg', 'map'", verbose_name="Nama Icon")
    title = models.CharField(max_length=200, verbose_name="Judul Tahapan")
    desc = models.TextField(verbose_name="Deskripsi Detail Tahapan")

    class Meta:
        verbose_name_plural = "Tahapan Pelaksanaan Layanan"

    def __str__(self):
        return f"{self.service.title} - {self.title}"
    
# === 4. TABEL LOKASI (Locations) ===
class Location(models.Model):
    PROVINCE_CODE_CHOICES = [
        ('11', '11 - Aceh'), ('12', '12 - Sumatera Utara'), ('13', '13 - Sumatera Barat'),
        ('14', '14 - Riau'), ('15', '15 - Jambi'), ('16', '16 - Sumatera Selatan'),
        ('17', '17 - Bengkulu'), ('18', '18 - Lampung'), ('19', '19 - Kepulauan Bangka Belitung'),
        ('21', '21 - Kepulauan Riau'), ('31', '31 - DKI Jakarta'), ('32', '32 - Jawa Barat'),
        ('33', '33 - Jawa Tengah'), ('34', '34 - Daerah Istimewa Yogyakarta'), ('35', '35 - Jawa Timur'),
        ('36', '36 - Banten'), ('51', '51 - Bali'), ('52', '52 - Nusa Tenggara Barat'),
        ('53', '53 - Nusa Tenggara Timur'), ('61', '61 - Kalimantan Barat'), ('62', '62 - Kalimantan Tengah'),
        ('63', '63 - Kalimantan Selatan'), ('64', '64 - Kalimantan Timur'), ('65', '65 - Kalimantan Utara'),
        ('71', '71 - Sulawesi Utara'), ('72', '72 - Sulawesi Tengah'), ('73', '73 - Sulawesi Selatan'),
        ('74', '74 - Sulawesi Tenggara'), ('75', '75 - Gorontalo'), ('76', '76 - Sulawesi Barat'),
        ('81', '81 - Maluku'), ('82', '82 - Maluku Utara'), ('91', '91 - Papua'),
        ('92', '92 - Papua Barat'), ('93', '93 - Papua Selatan'), ('94', '94 - Papua Tengah'),
        ('95', '95 - Papua Pegunungan'), ('96', '96 - Papua Barat Daya'),
    ]

    nama_provinsi = models.CharField(max_length=150, verbose_name="Nama Provinsi")
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    kode_wilayah = models.CharField(
        max_length=2, choices=PROVINCE_CODE_CHOICES, unique=True, null=True, blank=True, verbose_name="Kode Provinsi BPS"
    )
    geom = models.TextField(null=True, blank=True, verbose_name="Geometri Poligon Peta")

    class Meta:
        verbose_name_plural = "Lokasi Wilayah"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nama_provinsi)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nama_provinsi} ({self.kode_wilayah})"

# === 4b. TABEL KABUPATEN / KOTA (Regencies) ===
class Regency(models.Model):
    provinsi = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='regencies', verbose_name="Provinsi")
    kode_kab = models.CharField(max_length=10, unique=True, verbose_name="Kode Kab/Kota")
    nama = models.CharField(max_length=200, verbose_name="Nama Kabupaten/Kota")
    latitude = models.FloatField(default=0, verbose_name="Latitude")
    longitude = models.FloatField(default=0, verbose_name="Longitude")

    class Meta:
        verbose_name_plural = "Kabupaten / Kota"
        ordering = ['kode_kab']

    @property
    def display_name(self):
        if self.nama.startswith('Kota ') or self.nama.startswith('Kabupaten ') or self.nama.startswith('Kab. '):
            return self.nama
        return f"Kab. {self.nama}"

    def __str__(self):
        return f"{self.display_name} ({self.provinsi.nama_provinsi})"

    
# === 5. TABEL KLIEN (Clients) ===
class ClientGroup(models.Model):
    SECTOR_CHOICES = [
        ('swasta', 'Sektor Swasta'),
        ('publik', 'Sektor Publik'),
    ]

    nama = models.CharField(max_length=200, verbose_name="Nama Group / Perusahaan Utama")
    sektor = models.CharField(
        max_length=10, 
        choices=SECTOR_CHOICES, 
        default='swasta', 
        verbose_name="Kategori Sektor"
    )
    logo = models.ImageField(upload_to='clients/logos/', blank=True, help_text="Logo grup untuk bagian partner ticker")

    class Meta:
        verbose_name_plural = "Group Klien (Perusahaan Utama)"
        ordering = ['nama']

    def __str__(self):
        return f"{self.nama} ({self.get_sektor_display()})"

class Client(models.Model):
    nama = models.CharField(max_length=200, verbose_name="Nama Anak Perusahaan / Klien")
    group = models.ForeignKey(ClientGroup, on_delete=models.CASCADE, related_name='clients', null=True, blank=True, verbose_name="Group / Perusahaan Utama")

    class Meta:
        verbose_name_plural = "Klien (Anak Perusahaan)"
        ordering = ['nama']

    def __str__(self):
        if self.group:
            return f"{self.group.nama} — {self.nama}"
        return self.nama
    
# === 6. TABEL PROYEK (Experiences) ===
class Project(models.Model):
    name = models.CharField(max_length=250, verbose_name="Nama Proyek")
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    tahun = models.IntegerField(verbose_name="Tahun Pelaksanaan")
    image = models.ImageField(upload_to='projects/thumbs/', verbose_name="Foto Kartu Proyek")
    description = models.TextField(verbose_name="Deskripsi Project")

    intro = models.TextField(blank=True, verbose_name="Paragraf Pembuka Detail")
    challenge = models.TextField(blank=True, verbose_name="Tantangan & Kondisi Awal")
    methodology = models.TextField(blank=True, verbose_name="Pendekatan & Metodologi Kerja")
    result = models.TextField(blank=True, verbose_name="Hasil & Dampak Ekologis Terukur")
    pdf_cover = models.ImageField(upload_to='projects/pdf_covers/', blank=True, null=True, verbose_name="Sampul Modul PDF")
    pdf_file = models.FileField(upload_to='projects/pdf_files/', blank=True, null=True, verbose_name="Berkas Modul Laporan Teknis (PDF)")

    client_group = models.ForeignKey(ClientGroup, on_delete=models.SET_NULL, null=True, blank=True, related_name='projects', verbose_name="Perusahaan Utama (Group)")
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True, related_name='projects', verbose_name="Klien (Anak Perusahaan)")
    service_portfolio = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, related_name='projects', verbose_name="Sesuai Portofolio Layanan")
    locations = models.ManyToManyField(Location, blank=True, related_name='projects', verbose_name="Lokasi Wilayah Provinsi")
    regencies = models.ManyToManyField(Regency, blank=True, related_name='projects', verbose_name="Lokasi Kabupaten/Kota")
    categories = models.ManyToManyField(Category, related_name='projects', verbose_name="Kategori Proyek")

    class Meta:
        verbose_name_plural = "Proyek (Experience)"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    @property
    def client_display_name(self):
        """
        Menampilkan nama mitra proyek: Anak Perusahaan (Group) atau Group saja jika berdiri sendiri.
        """
        if self.client:
            grp = self.client_group or getattr(self.client, 'group', None)
            if grp and grp.nama != self.client.nama:
                return f"{self.client.nama} ({grp.nama})"
            return self.client.nama
        elif self.client_group:
            return self.client_group.nama
        return "Kemitraan Strategis BPH"

    @property
    def locations_hierarchy(self):
        """
        Mengelompokkan kabupaten/kota per provinsi secara hierarkis (Bab Provinsi -> Subbab Kab/Kota).
        """
        regencies_by_prov = {}
        for reg in self.regencies.select_related('provinsi').order_by('nama'):
            prov_id = reg.provinsi_id
            if prov_id not in regencies_by_prov:
                regencies_by_prov[prov_id] = []
            regencies_by_prov[prov_id].append(reg)

        all_locs = list(self.locations.all().order_by('nama_provinsi'))
        existing_loc_ids = {loc.id for loc in all_locs}

        for prov_id, regs in regencies_by_prov.items():
            if prov_id not in existing_loc_ids and regs:
                all_locs.append(regs[0].provinsi)
                existing_loc_ids.add(prov_id)

        all_locs.sort(key=lambda x: x.nama_provinsi)

        hierarchy = []
        for loc in all_locs:
            regs = regencies_by_prov.get(loc.id, [])
            hierarchy.append({
                'provinsi': loc,
                'regencies': regs,
                'regencies_count': len(regs)
            })
        return hierarchy


# === 6b. TABEL MATRIKS CAPAIAN KINERJA PROYEK ===
class ProjectMetric(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='metrics', verbose_name="Untuk Proyek")
    parameter = models.CharField(max_length=200, verbose_name="Parameter Monitoring")
    target = models.CharField(max_length=200, verbose_name="Target Awal")
    actual = models.CharField(max_length=200, verbose_name="Realisasi Akhir Lapangan")

    class Meta:
        verbose_name_plural = "Matriks Capaian Kinerja Proyek"

    def __str__(self):
        return f"{self.project.name} - {self.parameter}"
    
# === 7. TABEL CERITA LAPANGAN (Stories) ===
class Story(models.Model):
    judul = models.CharField(max_length=250, verbose_name="Judul Cerita")
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    tanggal = models.DateField(default=timezone.now, verbose_name="Tanggal Rilis")

    author = models.CharField(max_length=100, blank=True, verbose_name="Penulis")

    lokasi = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, related_name='stories', verbose_name="Lokasi Wilayah")
    short = models.TextField(help_text="Ringkasan pendek yang muncul di kartu depan")
    deskripsi = models.TextField(verbose_name="Isi Cerita Lengkap")
    views_count = models.PositiveIntegerField(default=0, verbose_name="Jumlah Tayangan")
    gambar = models.ImageField(upload_to='stories/', blank=True, null=True, verbose_name="Foto Cerita")
    project = models.ForeignKey(Project, on_delete=models.SET_NULL, null=True, blank=True, related_name='stories')

    class Meta:
        verbose_name_plural = "Cerita Lapangan"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.judul)
        if self.gambar:
            convert_image_to_webp(self.gambar, target_folder='stories')
        super().save(*args, **kwargs)

    def __str__(self):
        return self.judul

    @property
    def author_profile(self):
        from django.apps import apps
        Profile = apps.get_model('core', 'Profile')
        TeamMember = apps.get_model('core', 'TeamMember')
        if not self.author:
            return None
        author_name = self.author.strip()
        p = Profile.objects.filter(nama_lengkap__iexact=author_name).first()
        if not p:
            p = Profile.objects.filter(user__username__iexact=author_name).first()
        if p and p.foto_profil:
            return p
        tm = TeamMember.objects.filter(nama__icontains=author_name).first()
        if tm and tm.foto:
            class TeamShim:
                foto_profil = tm.foto
                nama_lengkap = tm.nama
            return TeamShim()
        return p
    
# === 8. TABEL ARTIKEL (Articles) ===
class Article(models.Model):
    judul = models.CharField(max_length=250, verbose_name="Judul Artikel")
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    tanggal = models.DateField(default=timezone.now, verbose_name="Tanggal Terbit")
    
    # Author otomatis mengambil nama user login dan terkunci
    author = models.CharField(max_length=100, blank=True, verbose_name="Penulis")
    
    short = models.TextField(help_text="Ringkasan pendek artikel")
    deskripsi = models.TextField(verbose_name="Konten Artikel Lengkap")
    views_count = models.PositiveIntegerField(default=0, verbose_name="Jumlah Tayangan")
    gambar = models.ImageField(upload_to='articles/', blank=True, null=True, verbose_name="Foto Utama Artikel")

    class Meta:
        verbose_name_plural = "Artikel & Wawasan Teknis"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.judul)
        if self.gambar:
            convert_image_to_webp(self.gambar, target_folder='articles')
        super().save(*args, **kwargs)

    def __str__(self):
        return self.judul

    @property
    def author_profile(self):
        from django.apps import apps
        Profile = apps.get_model('core', 'Profile')
        TeamMember = apps.get_model('core', 'TeamMember')
        if not self.author:
            return None
        author_name = self.author.strip()
        p = Profile.objects.filter(nama_lengkap__iexact=author_name).first()
        if not p:
            p = Profile.objects.filter(user__username__iexact=author_name).first()
        if p and p.foto_profil:
            return p
        tm = TeamMember.objects.filter(nama__icontains=author_name).first()
        if tm and tm.foto:
            class TeamShim:
                foto_profil = tm.foto
                nama_lengkap = tm.nama
            return TeamShim()
        return p

# === 9. TABEL MODUL DOKUMENTASI STRATEGIS (Modul) ===
class Modul(models.Model):
    judul = models.CharField(max_length=200, verbose_name="Judul Dokumen Publikasi")
    deskripsi = models.TextField(blank=True, verbose_name="Deskripsi Singkat", help_text="Opsional. Ringkasan singkat mengenai isi dokumen.")
    file_dokumen = models.FileField(upload_to='documents/', blank=True, verbose_name="Berkas File (PDF/Docs)")
    url_dokumen = models.URLField(blank=True, verbose_name="URL / Link Dokumen Eksternal", help_text="Opsional. Isi jika dokumen diakses via link eksternal (Google Drive, dsb).")
    tanggal_rilis = models.DateField(default=timezone.now, verbose_name="Tanggal Unggah")

    class Meta:
        verbose_name_plural = "Modul Dokumentasi"

    def __str__(self):
        return self.judul

# === 10. TABEL PESAN KONTAK (Contact Messages) ===
class ContactMessage(models.Model):
    nama_lengkap = models.CharField(max_length=150, verbose_name="Nama Lengkap")
    email = models.EmailField(verbose_name="Alamat Email")
    subjek = models.CharField(max_length=200, verbose_name="Subjek / Nama Instansi")
    pesan = models.TextField(verbose_name="Detail Pesan / Pertanyaan")
    tanggal_kirim = models.DateTimeField(auto_now_add=True, verbose_name="Waktu Kirim")
    is_read = models.BooleanField(default=False, verbose_name="Sudah Dibaca")
    
    class Meta:
        verbose_name_plural = "Pesan Masuk Kontak"

    def __str__(self):
        return f"Pesan dari {self.nama_lengkap} - {self.subjek}"
    
# === 11. TABEL GALERI DOKUMENTASI ===
class Gallery(models.Model):
    caption = models.CharField(max_length=250, verbose_name="Keterangan Foto / Caption")
    gambar = models.ImageField(upload_to='gallery/', verbose_name="File Foto")
    folder = models.ForeignKey(Folder, on_delete=models.CASCADE, related_name='images', null=True, blank=True, verbose_name="Dimasukkan ke Folder")
    kategori = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='galleries', verbose_name="Kategori Filter")
    tanggal_upload = models.DateField(default=timezone.now, verbose_name="Tanggal Dokumentasi")

    class Meta:
        verbose_name_plural = "Galeri Dokumentasi"

    def save(self, *args, **kwargs):
        if self.gambar:
            convert_image_to_webp(self.gambar, target_folder='gallery')
        super().save(*args, **kwargs)

    def __str__(self):
        return self.caption

# === 12. TABEL KUSTOM EKSTENSI PROFIL USER PENGGUNA ===
class Profile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('contributor', 'Contributor'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    nama_lengkap = models.CharField(max_length=150, unique=True, blank=True, null=True, verbose_name="Nama Lengkap")
    foto_profil = models.ImageField(upload_to='profile_pics/', blank=True, null=True, verbose_name="Foto Profil")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='admin', verbose_name="Role Pengguna")
    encrypted_password = models.TextField(blank=True, null=True, verbose_name="Password Terenkripsi")

    def set_encrypted_password(self, raw_password: str):
        if raw_password:
            self.encrypted_password = encrypt_password(raw_password)
            self.save(update_fields=['encrypted_password'])

    def get_decrypted_password(self):
        return decrypt_password(self.encrypted_password)

    def __str__(self):
        return f"Profile {self.user.username}"

# === 13. TABEL TIM AHLI KAMI (Team Members) ===
class TeamMember(models.Model):
    CATEGORY_CHOICES = [
        ('advisors', 'Advisors'),
        ('executives', 'Executives'),
        ('staff', 'Staff'),
        ('associates', 'Associates'),
    ]

    nama = models.CharField(max_length=255, verbose_name="Nama Lengkap & Gelar")
    jabatan = models.CharField(max_length=255, verbose_name="Jabatan / Posisi")
    bio = models.TextField(blank=True, null=True, verbose_name="Bio / Cerita Singkat", help_text="Opsional. Boleh dikosongkan.")
    kategori = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='advisors', verbose_name="Kategori Tim")
    foto = models.ImageField(upload_to='team/', verbose_name="Foto Profil Anggota")
    urutan = models.IntegerField(default=0, help_text="Angka lebih kecil tampil lebih dulu (0, 1, 2...)", verbose_name="Urutan Tampil")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Tim Ahli Kami"
        ordering = ['urutan', 'id']

    def __str__(self):
        return f"{self.nama} - {self.jabatan} ({self.get_kategori_display()})"

# === 14. TABEL INFOGRAFIS ===
class Infografis(models.Model):
    deskripsi = models.TextField(default='', verbose_name="Deskripsi Infografis")
    gambar = models.ImageField(upload_to='infografis/', verbose_name="Berkas Gambar/Infografis")
    tanggal_unggah = models.DateField(default=timezone.now, verbose_name="Tanggal Unggah")

    class Meta:
        verbose_name_plural = "Infografis & Data Visual"
        ordering = ['-tanggal_unggah', '-id']

    def __str__(self):
        if self.deskripsi:
            return self.deskripsi[:50] + "..." if len(self.deskripsi) > 50 else self.deskripsi
        return "Infografis"

# === 15. TABEL VIDEO KEGIATAN ===
class Video(models.Model):
    judul = models.CharField(max_length=200, verbose_name="Judul Video Kegiatan")
    url_video = models.URLField(verbose_name="Link Video (YouTube/Lainnya)")
    thumbnail = models.ImageField(upload_to='video_thumbnails/', null=True, blank=True, verbose_name="Thumbnail Khusus (Opsional, untuk selain YT)")
    tanggal_unggah = models.DateField(default=timezone.now, verbose_name="Tanggal Unggah")

    class Meta:
        verbose_name_plural = "Galeri Video Kegiatan"
        ordering = ['-tanggal_unggah', '-id']

    def __str__(self):
        return self.judul

    @property
    def youtube_id(self):
        import re
        # Support watch?v=, youtu.be/, embed/, and shorts/
        match = re.search(r'(?:v=|youtu\.be/|youtube\.com/embed/|youtube\.com/shorts/)([^&?/#]+)', self.url_video)
        if match:
            return match.group(1)
        return None

    @property
    def youtube_thumbnail(self):
        yt_id = self.youtube_id
        if yt_id:
            # Menggunakan hqdefault.jpg karena maxresdefault tidak selalu tersedia untuk semua video
            return f"https://img.youtube.com/vi/{yt_id}/hqdefault.jpg"
        return None

    @property
    def display_thumbnail_url(self):
        if self.thumbnail:
            return self.thumbnail.url
        return self.youtube_thumbnail

# --- LOGIKA AUTOMATIC SIGNALS DJANGO ---
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()
class Program(models.Model):
    judul = models.CharField(max_length=250, verbose_name="Judul Program")
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    tanggal = models.DateField(default=timezone.now, verbose_name="Tanggal Dibuat")
    
    # Author otomatis mengambil nama user login dan terkunci
    author = models.CharField(max_length=100, blank=True, verbose_name="Penulis")
    
    short = models.TextField(help_text="Ringkasan pendek program")
    deskripsi = models.TextField(verbose_name="Konten Program Lengkap")
    views_count = models.PositiveIntegerField(default=0, verbose_name="Jumlah Tayangan")
    gambar = models.ImageField(upload_to='programs/', verbose_name="Foto Utama Program")

    class Meta:
        verbose_name_plural = "Program"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.judul)
        if self.gambar:
            convert_image_to_webp(self.gambar, target_folder='programs')
        super().save(*args, **kwargs)

    def __str__(self):
        return self.judul

    @property
    def author_profile(self):
        from django.apps import apps
        Profile = apps.get_model('core', 'Profile')
        TeamMember = apps.get_model('core', 'TeamMember')
        if not self.author:
            return None
        author_name = self.author.strip()
        p = Profile.objects.filter(nama_lengkap__iexact=author_name).first()
        if not p:
            p = Profile.objects.filter(user__username__iexact=author_name).first()
        if p and p.foto_profil:
            return p
        tm = TeamMember.objects.filter(nama__icontains=author_name).first()
        if tm and tm.foto:
            class TeamShim:
                foto_profil = tm.foto
                nama_lengkap = tm.nama
            return TeamShim()
        return p


@receiver(models.signals.m2m_changed, sender=Project.regencies.through)
def sync_project_provinces(sender, instance, action, **kwargs):
    if action in ['post_add', 'post_remove', 'post_clear']:
        provinces = Location.objects.filter(regencies__in=instance.regencies.all()).distinct()
        if provinces.exists():
            instance.locations.add(*provinces)

-- Jalankan seluruh isi file ini di Supabase: SQL Editor > New query > Run
-- Aman dijalankan ulang (tidak menimpa data yang sudah ada).

create table if not exists harga_tiket (
  id      serial primary key,
  hari    text    not null,
  sesi    text    not null check (sesi in ('Siang', 'Malam')),
  harga   integer not null check (harga >= 0),
  urutan  integer not null default 0,
  unique (hari, sesi)
);

create table if not exists pengaturan (
  kunci text primary key,
  nilai integer not null
);

create table if not exists tiket (
  id           bigserial primary key,
  kode         text not null unique,
  nota         text not null,
  nama         text not null,
  hari         text not null,
  sesi         text not null,
  jenis        text not null check (jenis in ('Reguler', 'VIP')),
  harga        integer not null,
  sudah_masuk  boolean not null default false,
  waktu_masuk  timestamptz,
  minuman_sisa integer not null default 0,
  dibuat_pada  timestamptz not null default now()
);

create index if not exists tiket_nota_idx  on tiket (nota);
create index if not exists tiket_waktu_idx on tiket (dibuat_pada);

-- Kunci tabel dari akses publik. Aplikasi memakai service key di server, jadi tetap bisa akses.
alter table harga_tiket enable row level security;
alter table pengaturan  enable row level security;
alter table tiket       enable row level security;

-- Harga awal
insert into harga_tiket (hari, sesi, harga, urutan) values
  ('Hari 1', 'Siang', 50000, 1),
  ('Hari 1', 'Malam', 55000, 2),
  ('Hari 2', 'Siang', 60000, 3),
  ('Hari 2', 'Malam', 65000, 4),
  ('Minggu', 'Siang', 90000, 5),
  ('Minggu', 'Malam', 95000, 6)
on conflict (hari, sesi) do nothing;

insert into pengaturan (kunci, nilai) values ('vip_tambahan', 10000)
on conflict (kunci) do nothing;

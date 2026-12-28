#!/bin/bash
# Sadece VLC'leri açar; simülasyonu IDE'den başlatırsın (Video config'i, Cmdenv önerilir).
# Kullanım:  proje klasöründe  bash video_vlc.sh
#   1) Bu script'i çalıştır -> SAĞ pencere (ALINAN) açılır, siyah bekler.
#   2) IDE'den simülasyonu başlat.
#   3) Script, simülasyon zamanı 8 s olunca (ağ oturduktan sonra) gönderici VLC'yi kendisi açar.
#   Bitirmek için: Ctrl+C (iki VLC de kapanır).
DIR="$(cd "$(dirname "$0")" && pwd)"            # bu script'in bulunduğu klasör = proje klasörü
VIDEO="$DIR/video/test.mp4"
LOG="$DIR/results/video_log.txt"   # simülasyonun olay logu (ini: cmdenv-output-file)

for t in tapa tapb; do
  if ! ip link show $t 2>/dev/null | grep -q ",UP"; then
    echo "HATA: $t yok ya da kapalı. Önce:"
    echo "  README.md, 3. adım (TAP kartları)"
    exit 1
  fi
done

# eski VLC'ler açık kaldıysa kapat
pkill -f "rtp://192.168.3.20:4004" 2>/dev/null
pkill -f "dst=192.168.2.1,port=4004" 2>/dev/null
sleep 1
trap 'kill $(jobs -pr) 2>/dev/null; echo; echo ">>> VLCler kapatıldı."' EXIT

# SAĞ pencere: simüle ağdan geçip gelen video (1 s tampon)
vlc -I dummy --no-video-title-show --video-title "ALINAN " --video-x 700 --video-y 80 \
    --network-caching=1000 rtp://192.168.3.20:4004 > /dev/null 2>&1 &
echo ">>> ALINAN penceresi açıldı. Simülasyonu Video config başlat"

rm -f "$LOG"
# simülasyon tapa'ya bağlanana kadar bekle (bağlanınca NO-CARRIER kalkar)
while ip link show tapa | grep -q NO-CARRIER; do sleep 0.2; done
echo ">>> Simülasyon bağlandı. Ağın oturması bekleniyor; gönderici simülasyon zamanı 8 s olunca başlayacak..."

# Olay logunu süzüp göster: arıza, OSPF komşuluk değişimi, sink ağına (192.168.3.0/24) giden rota, BGP oturum/UPDATE
echo "------------------------- önemli olaylar (simülasyon zamanı) -------------------------"
tail -F -n +1 "$LOG" 2>/dev/null | gawk '
  function yaz(renk, t, tur, metin) { satir=sprintf("%s  %s", tur, metin)
      if (satir==son && t==sont) return; son=satir; sont=t
      printf "\033[%sm%9.3f  %s\033[0m\n", renk, t, satir; fflush() }
  { t=$1; m=$2; sub(/^\([A-Za-z0-9]+\)SmallNetwork\./,"",m); sub(/:$/,"",m); r=m; sub(/\..*/,"",r); $1=$2=""; msg=substr($0,3) }
  m=="scenarioManager" && msg ~ /Doing stage 0/ {
      match(msg,/operation inet::[A-Za-z]+/); op=substr(msg,RSTART+16,RLENGTH-16); n=split(msg,x,"."); 
      yaz("1;31", t, "!!! ARIZA     ", op " -> " x[n]); next }
  m=="scenarioManager" && msg ~ /processing <(disconnect|connect)>/ {
      match(msg,/<[a-z]+>/); yaz("1;31", t, "!!! ARIZA     ", "link " substr(msg,RSTART+1,RLENGTH-2)); next }
  msg ~ /Changing neighborhood state/ && msg ~ /Full/ {
      match(msg,/of [0-9.]+/); kom=substr(msg,RSTART+3,RLENGTH-3)
      durum=(msg ~ /to .Full./) ? "kuruldu (Full)" : "KOPTU (Full -> " gensub(/.*to .([A-Za-z]+).*/,"\\1",1,msg) ")"
      yaz("33", t, "OSPF komşuluk", sprintf("%-3s komşu %-13s %s", r, kom, durum)); next }
  m ~ /routingTable$/ && msg ~ /^add route .* 192\.168\.3\.0\/24/ {
      match(msg,/gw:[0-9.]+/); gw=substr(msg,RSTART+3,RLENGTH-3); match(msg,/if:[a-z0-9]+/); itf=substr(msg,RSTART+3,RLENGTH-3)
      tip=substr(msg, index(msg,"route ")+6, 1); yeni=tip " " gw " " itf
      if ((r in rota) && rota[r]==yeni) next; eski=(r in rota) ? rota[r] : "yok"; rota[r]=yeni
      sub(/^O /,"OSPF ",eski); sub(/^B /,"BGP ",eski)
      yaz("36", t, "ROTA değişti ", sprintf("%-3s -> sink ağı: %-26s (önce: %s)", r, (tip=="B"?"BGP ":"OSPF ") gw " " itf, eski)); next }
  m ~ /bgp$/ && msg ~ /Sending BGP (Open|Update) message to/ {
      match(msg,/to [0-9.]+/); k=substr(msg,RSTART+3,RLENGTH-3); tur=(msg ~ /Open/)?"OPEN  ":"UPDATE"
      yaz("32", t, "BGP          ", sprintf("%-3s %s gönderdi -> %s", r, tur, k)); next }
  m ~ /bgp$/ && msg ~ /[Hh]old/ && msg !~ /Hold time:/ { yaz("1;32", t, "BGP          ", r " " msg); next }
' &

# gönderici simülasyon zamanı 8 s'de başlasın (ağ ~7 s'de hazır; büyük topolojiyle ve test akışıyla aynı an)
# simülasyon zamanı, olay logunun son satırının ilk sütunundan okunur
BASLA=8
while :; do
  T=$(tail -n 1 "$LOG" 2>/dev/null | awk '{print $1+0}')
  awk -v t="${T:-0}" -v b=$BASLA 'BEGIN{exit !(t>=b)}' && break
  ip link show tapa | grep -q NO-CARRIER && { echo ">>> Simülasyon erken bitti."; exit 1; }
  sleep 0.1
done
echo ">>> t = ${T} s: gönderici başlıyor."

# SOL pencere: gönderilen video (aynı akış hem ekrana hem ağa)
vlc -I dummy --no-video-title-show --video-title "GONDERILEN " --video-x 20 --video-y 80 \
    "$VIDEO" --loop --sout '#duplicate{dst=display,dst=rtp{mux=ts,dst=192.168.2.1,port=4004}}' > /dev/null 2>&1 &
echo ">>> Görüntü ~8. s'de gelir, 20. s'de donar (H2 çöker), ~24. s'de döner. Bitirmek için Ctrl+C."


# simülasyon bitince (tapa yine NO-CARRIER olunca) kapat
sleep 3
while ! ip link show tapa | grep -q NO-CARRIER; do sleep 1; done
echo ">>> Simülasyon bitti."
sleep 2

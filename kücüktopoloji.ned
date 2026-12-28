import inet.node.ospfv2.OspfRouter;
import inet.node.bgp.BgpRouter;
import inet.node.inet.StandardHost;
import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.common.scenario.ScenarioManager;
import inet.visualizer.canvas.integrated.IntegratedCanvasVisualizer;
import inet.common.misc.ThruputMeteringChannel;

// ---------------- Kanal tipleri (global: büyük topoloji de kullanacak) ----------------
// AS içi OSPF linkleri ve ana eBGP linki
channel CoreLink extends ThruputMeteringChannel
{
    datarate = 100Mbps;
    delay = default(1ms);         // bağlantıda { delay = ...; } ile değiştirilebilir
    thruputDisplayFormat = "b";   // link üzerinde anlık bant genişliği (örn. "512k")
}

// Yedek eBGP linki (uzun hat -> arıza sonrası delay grafiğinde basamak)
channel BackupLink extends ThruputMeteringChannel
{
    datarate = 100Mbps;
    delay = default(10ms);
    thruputDisplayFormat = "b";
}

// Host - router (kısa LAN kablosu, Ethernet)
channel EdgeLink extends ThruputMeteringChannel
{
    datarate = 100Mbps;           // Ethernet: standart hız olmak zorunda
    delay = default(0.1ms);
    thruputDisplayFormat = "b";
}

// ---------------- Küçük topoloji: 8 router, 2 AS ----------------
network SmallNetwork
{
   // @display("bgb=1200,560");     //çizim alanı toplam boyut

    submodules:
        configurator: Ipv4NetworkConfigurator {
            @display("p=60,40");
        }
        scenarioManager: ScenarioManager {
            @display("p=60,110");
        }
        visualizer: IntegratedCanvasVisualizer {
            @display("p=60,180");
        }

        // ===== AS 65001 - halka =====
        source: StandardHost {
            @display("p=120,500;i=device/pc");
            gates:
                ethg[1];
        }
        H1: OspfRouter {
            @display("p=120,330");
            gates:
                pppg[2]; // D1in sadece 0 ve 1 numaralı gatesleri var
                ethg[1];
        }
        H2: OspfRouter {
            @display("p=270,200");
            gates:
                pppg[2];
        }
        H3: BgpRouter {
            @display("p=420,330;i=,red");
            gates:
                pppg[3];  // D3ün sadece 0 ve 1 ve 2 numaralı gatesleri var
        }
        H4: BgpRouter {
            @display("p=270,460;i=,blue");
            gates:
                pppg[3];
        }

        // ===== AS 65003 - hiyerarşik =====
        E1: BgpRouter {
            @display("p=620,330;i=,red");
            gates:
                pppg[3];
        }
        C1: OspfRouter {
            @display("p=770,200");
            gates:
                pppg[3];
        }
        C2: BgpRouter {
            @display("p=770,460;i=,blue");
            gates:
                pppg[4];
        }
        E3: OspfRouter {
            @display("p=920,330");
            gates:
                pppg[2];
                ethg[1];
        }
        sink: StandardHost {
            @display("p=1080,330;i=device/pc");
            gates:
                ethg[1];
        }

    connections:
        // Gecikmeler: şehirler arası fiber mesafesi (büyük topolojiyle ortak model, SORU_CEVAP E38)
        // --- AS 65001 içi (OSPF, halka) ---
        H1.pppg[0] <--> CoreLink { delay = 2.8ms; } <--> H2.pppg[0];       // İstanbul–Atina; ana yol  D1'in 0. kapısı ↔ D2'nin 0. kapısı │ D1'in ppp0'ı ve D2'nin ppp0'ı birbirine bakıyor
        H1.pppg[1] <--> CoreLink { delay = 16.2ms; } <--> H4.pppg[0];      // İstanbul–Lizbon
        H2.pppg[1] <--> CoreLink { delay = 8.3ms; } <--> H3.pppg[0];       // Atina–Marsilya; ana yol
        H3.pppg[1] <--> CoreLink { delay = 6.6ms; } <--> H4.pppg[1];       // Marsilya–Lizbon

        // --- AS'ler arası (eBGP) ---
        H3.pppg[2] <--> CoreLink { delay = 46.4ms; } <--> E1.pppg[0];      // ana eBGP (Kızıldeniz kablosu)
        H4.pppg[2] <--> BackupLink { delay = 99.3ms; } <--> C2.pppg[0];    // yedek eBGP (uzun hat)

         // --- AS 65003 içi (OSPF, hiyerarşik) ---
        E1.pppg[1] <--> CoreLink { delay = 3.1ms; } <--> C1.pppg[0];       // ana yol
        E1.pppg[2] <--> CoreLink { delay = 5.2ms; } <--> C2.pppg[1];
        C1.pppg[1] <--> CoreLink { delay = 6.3ms; } <--> E3.pppg[0];       // ana yol
        C2.pppg[2] <--> CoreLink { delay = 8.8ms; } <--> E3.pppg[1];
        C1.pppg[2] <--> CoreLink { delay = 2.6ms; } <--> C2.pppg[3];       // çekirdek-çekirdek (cost 30)

        // --- Host'lar (Ethernet) ---
        source.ethg[0] <--> EdgeLink { delay = 1ms; } <--> H1.ethg[0];
        E3.ethg[0] <--> EdgeLink { delay = 1ms; } <--> sink.ethg[0];
}
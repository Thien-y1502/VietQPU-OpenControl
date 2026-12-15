// VietQPU v0.2.1 — Epi-Fluorescence Dichroic Optical & Microwave Enclosure (Stage 1 -> Stage 3 Scalable)
// Units: mm. Fabricate in matte-black SLA (prototype) or black-anodized 6061 Aluminum (non-magnetic!).
// ALL FASTENERS MUST BE NON-MAGNETIC BRASS OR NYLON M3!
//
// OPTICAL ARCHITECTURE (STANDARD LAB EPI-FLUORESCENCE — ZERO 45-DEG PCB MILLING!):
//   1. 520 nm Laser (+X from x=18, y=52) hits 567 nm LP Dichroic Mirror (45 deg at x=65, y=52)
//   2. Green 520 nm reflects 90 deg along +Y -> NA=0.65 Aspheric Lens (y=74) -> hits FLAT 2x2 mm
//      Diamond face mounted square on vertical 4L Pi-Match Omega PCB (XZ plane at y=88)
//   3. Residual green passes straight through 1.0 mm PCB aperture into Rear Conical Beam Dump (y=96..114)
//   4. Red NV fluorescence (637-800 nm) returns via SAME NA=0.65 lens along -Y -> passes STRAIGHT
//      through 567 nm Dichroic (which rejects 98% of back-scattered green!) -> Dielectric LP650 OD6
//      filter (y=32) -> Hot-Swap Detector Bay (y=12..24: PhotoTIA v0.2 in Stage 1-2 / SPAD Coupler in Stage 3!)
//   5. External Non-Magnetic Brass M6 Lead Screw (+X wall at y=88) translates NdFeB magnet with lid CLOSED!

$fn = 64;

box_l = 136;
box_w = 124;
box_h = 62;
wall  = 4;
rim_h = 4;

module v021_epi_enclosure() {
    difference() {
        cube([box_l, box_w, box_h]);
        translate([wall, wall, wall])
            cube([box_l - 2*wall, box_w - 2*wall, box_h]);
        // Labyrinth light-trap lid step
        translate([wall/2, wall/2, box_h - rim_h])
            cube([box_l - wall, box_w - wall, rim_h + 1]);

        // External Brass M6 Zeeman Magnet Lead Screw (+X wall at y=105, z=32 — 17 mm clear of Right SMA at y=88!)
        translate([box_l - wall - 1, 105, 32]) rotate([0, 90, 0]) cylinder(d=6.2, h=wall+2);
        // Left SMA RF IN (-X wall) & Right SMA 50-Ohm Load / VNA Port-2 (+X wall) aligned to PCB y=88, z=31.65
        translate([-1, 88, 31.65]) rotate([0, 90, 0]) cylinder(d=6.5, h=wall+2);
        translate([box_l - wall - 1, 88, 31.65]) rotate([0, 90, 0]) cylinder(d=6.5, h=wall+2);
        // Shielded USB / Separate-LDO Power Grommet (-X wall near detector bay)
        translate([-1, 20, 22]) rotate([0, 90, 0]) cylinder(d=10.0, h=wall+2);
    }

    // 1. 520 nm Laser Barrel Cradle along +X (x=18, y=52, z=32.0 exact)
    translate([18, 52, wall]) difference() {
        translate([-8, -10, 0]) cube([16, 20, 38]);
        translate([-9, 0, 28]) rotate([0, 90, 0]) cylinder(d=12.3, h=18);
    }

    // 2. 45-Degree 567 nm Dichroic Mirror Cage Mount at (65, 52, z=32.0 center)
    translate([65, 52, wall]) rotate([0, 0, 45]) difference() {
        translate([-16, -3, 0]) cube([32, 6, 44]);
        translate([-13.0, -1.6, 15]) cube([26.0, 3.2, 26]); // 25.4x36 mm standard dichroic slot centered z=32
    }

    // 3. NA=0.65 Aspheric Condenser Lens / Stage 3 Objective Thread Mount at (65, 74, z=32.0 exact)
    translate([65, 74, wall]) difference() {
        translate([-15, -4, 0]) cube([30, 8, 40]);
        translate([0, -5, 28]) rotate([-90, 0, 0]) cylinder(d=14.0, h=10);
    }

    // 4. Vertical Square Mount for 40x30 mm 4L Pi-Match Omega PCB (XZ plane at y=88, x=43..83, z=16.65..46.65)
    //    PCB Omega center (u=22.0, v=15.35) aligns EXACTLY to optical axis (x=65.0, z=32.0)!
    translate([43, 86, wall]) difference() {
        cube([40, 6, 44]);
        translate([14, -1, 18]) cube([16, 8, 20]); // Rear optical clearance centered exactly on x=65, z=32
    }

    // 5. Rear Conical Matte-Black Beam Dump (+Y wall at x=65, y=98..118, z=32.0 exact)
    translate([65, 98, wall]) difference() {
        translate([-12, 0, 0]) cube([24, 20, 40]);
        translate([0, -1, 28]) rotate([-90, 0, 0]) cylinder(d1=16.0, d2=2.0, h=18);
    }

    // 6. Dielectric LP650 (OD6) Emission Filter Slot along -Y at (65, 32, z=32.0 center)
    translate([65, 32, wall]) difference() {
        translate([-16, -3, 0]) cube([32, 6, 44]);
        translate([-12.9, -1.6, 15]) cube([25.8, 3.2, 26]);
    }

    // 7. Hot-Swappable Detector Bay at (65, 14): PhotoTIA v0.2 / Plan-B Commercial Module / Stage 3 SPAD Coupler
    translate([45, 8, wall]) difference() {
        cube([40, 14, 14]);
        translate([3, 3, 2]) cube([34, 8, 13]);
    }

    // 8. Lid Safety Interlock Microswitch Pocket (Class 3B Laser Cutoff)
    translate([wall, wall, box_h - 18]) difference() {
        cube([16, 10, 12]);
        translate([2, 2, 2]) cube([12, 6, 11]);
    }
}

v021_epi_enclosure();

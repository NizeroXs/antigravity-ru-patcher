param(
    [switch]$WithRussian,
    [switch]$NoGui,
    [ValidateSet('gui', 'install', 'restore', 'status')][string]$Action = 'gui',
    [string]$AppPath
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName PresentationFramework
Add-Type -AssemblyName PresentationCore
Add-Type -AssemblyName WindowsBase

Add-Type -ReferencedAssemblies System.Drawing, PresentationCore, WindowsBase -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

public static class RegionPatch {
    public static int Apply(byte[] data) {
        byte[] source = System.Text.Encoding.ASCII.GetBytes("ineligible");
        byte[] target = System.Text.Encoding.ASCII.GetBytes("inexigible");
        int count = 0;
        for (int i = 0; i <= data.Length - source.Length; i++) {
            if (data[i] != source[0]) continue;
            int j = 1;
            while (j < source.Length && data[i + j] == source[j]) j++;
            if (j != source.Length) continue;
            Buffer.BlockCopy(target, 0, data, i, target.Length);
            count++;
            i += source.Length - 1;
        }
        return count;
    }
}

public static class LiquidGlassRenderer {
    private static double Clamp01(double v) { return v < 0.0 ? 0.0 : (v > 1.0 ? 1.0 : v); }
    private static double SmoothStep(double e0, double e1, double x) {
        double t = Clamp01((x - e0) / (e1 - e0));
        return t * t * (3.0 - 2.0 * t);
    }

    private static double SdRoundedBox(double px, double py, double cx, double cy, double hw, double hh, double r) {
        double qx = Math.Abs(px - cx) - hw + r;
        double qy = Math.Abs(py - cy) - hh + r;
        double mx = qx > 0.0 ? qx : 0.0;
        double my = qy > 0.0 ? qy : 0.0;
        double inner = qx > qy ? qx : qy;
        if (inner > 0.0) inner = 0.0;
        return Math.Sqrt(mx * mx + my * my) + inner - r;
    }

    private static void RoundedBoxNormal(double px, double py, double cx, double cy, double hw, double hh, double r, out double nx, out double ny) {
        const double eps = 0.75;
        double dx = SdRoundedBox(px + eps, py, cx, cy, hw, hh, r) - SdRoundedBox(px - eps, py, cx, cy, hw, hh, r);
        double dy = SdRoundedBox(px, py + eps, cx, cy, hw, hh, r) - SdRoundedBox(px, py - eps, cx, cy, hw, hh, r);
        double len = Math.Sqrt(dx * dx + dy * dy);
        if (len < 1e-6) { nx = 0.0; ny = -1.0; return; }
        nx = dx / len;
        ny = dy / len;
    }

    private static void BoxBlurH(float[] src, float[] dst, int w, int h, int radius) {
        double inv = 1.0 / (radius + radius + 1);
        for (int y = 0; y < h; y++) {
            int row = y * w * 3;
            double sr = 0, sg = 0, sb = 0;
            for (int i = -radius; i <= radius; i++) {
                int cx = i < 0 ? 0 : (i >= w ? w - 1 : i);
                int idx = row + cx * 3;
                sr += src[idx]; sg += src[idx + 1]; sb += src[idx + 2];
            }
            for (int x = 0; x < w; x++) {
                int o = row + x * 3;
                dst[o] = (float)(sr * inv);
                dst[o + 1] = (float)(sg * inv);
                dst[o + 2] = (float)(sb * inv);
                int xAdd = x + radius + 1; if (xAdd >= w) xAdd = w - 1;
                int xSub = x - radius; if (xSub < 0) xSub = 0;
                int iAdd = row + xAdd * 3;
                int iSub = row + xSub * 3;
                sr += src[iAdd] - src[iSub];
                sg += src[iAdd + 1] - src[iSub + 1];
                sb += src[iAdd + 2] - src[iSub + 2];
            }
        }
    }

    private static void BoxBlurV(float[] src, float[] dst, int w, int h, int radius) {
        double inv = 1.0 / (radius + radius + 1);
        int stride = w * 3;
        for (int x = 0; x < w; x++) {
            int col = x * 3;
            double sr = 0, sg = 0, sb = 0;
            for (int i = -radius; i <= radius; i++) {
                int cy = i < 0 ? 0 : (i >= h ? h - 1 : i);
                int idx = cy * stride + col;
                sr += src[idx]; sg += src[idx + 1]; sb += src[idx + 2];
            }
            for (int y = 0; y < h; y++) {
                int o = y * stride + col;
                dst[o] = (float)(sr * inv);
                dst[o + 1] = (float)(sg * inv);
                dst[o + 2] = (float)(sb * inv);
                int yAdd = y + radius + 1; if (yAdd >= h) yAdd = h - 1;
                int ySub = y - radius; if (ySub < 0) ySub = 0;
                int iAdd = yAdd * stride + col;
                int iSub = ySub * stride + col;
                sr += src[iAdd] - src[iSub];
                sg += src[iAdd + 1] - src[iSub + 1];
                sb += src[iAdd + 2] - src[iSub + 2];
            }
        }
    }

    private static void SampleRgb(float[] buf, int w, int h, double x, double y, out double r, out double g, out double b) {
        if (x < 0) x = 0; if (x > w - 1.001) x = w - 1.001;
        if (y < 0) y = 0; if (y > h - 1.001) y = h - 1.001;
        int x0 = (int)x; int y0 = (int)y;
        int x1 = x0 + 1; int y1 = y0 + 1;
        double fx = x - x0; double fy = y - y0;
        int i00 = (y0 * w + x0) * 3;
        int i10 = (y0 * w + x1) * 3;
        int i01 = (y1 * w + x0) * 3;
        int i11 = (y1 * w + x1) * 3;
        double w00 = (1 - fx) * (1 - fy), w10 = fx * (1 - fy), w01 = (1 - fx) * fy, w11 = fx * fy;
        r = buf[i00] * w00 + buf[i10] * w10 + buf[i01] * w01 + buf[i11] * w11;
        g = buf[i00 + 1] * w00 + buf[i10 + 1] * w10 + buf[i01 + 1] * w01 + buf[i11 + 1] * w11;
        b = buf[i00 + 2] * w00 + buf[i10 + 2] * w10 + buf[i01 + 2] * w01 + buf[i11 + 2] * w11;
    }

    public static float[] BuildWallpaper(int w, int h) {
        float[] bg = new float[w * h * 3];
        for (int y = 0; y < h; y++) {
            double v = (double)y / h;
            for (int x = 0; x < w; x++) {
                double u = (double)x / w;
                // Deep iOS 27 obsidian-indigo backdrop so Liquid Glass rims & chromatic aberration pop
                double vig = 1.0 - 0.35 * ((u - 0.5) * (u - 0.5) * 1.6 + (v - 0.5) * (v - 0.5) * 1.6);
                double r = (8.0 + 6.0 * u) * vig;
                double g = (11.0 + 10.0 * (1.0 - v)) * vig;
                double b = (24.0 + 18.0 * (1.0 - v) + 8.0 * u) * vig;

                // Luminous liquid shapes passing right across glass card & pill edges for visible refraction
                double d1 = (u - 0.20) * (u - 0.20) * 1.3 + (v - 0.22) * (v - 0.22) * 1.6;
                double o1 = Math.Exp(-d1 * 9.0);
                r += 14.0 * o1; g += 128.0 * o1; b += 235.0 * o1;

                double d2 = (u - 0.78) * (u - 0.78) * 1.2 + (v - 0.24) * (v - 0.24) * 1.5;
                double o2 = Math.Exp(-d2 * 8.0);
                r += 92.0 * o2; g += 68.0 * o2; b += 232.0 * o2;

                double d3 = (u - 0.80) * (u - 0.80) * 1.2 + (v - 0.76) * (v - 0.76) * 1.5;
                double o3 = Math.Exp(-d3 * 8.5);
                r += 210.0 * o3; g += 54.0 * o3; b += 178.0 * o3;

                double d4 = (u - 0.22) * (u - 0.22) * 1.3 + (v - 0.78) * (v - 0.78) * 1.6;
                double o4 = Math.Exp(-d4 * 8.5);
                r += 14.0 * o4; g += 188.0 * o4; b += 196.0 * o4;

                // Crisp high-contrast caustic wave ribbons behind buttons & card border
                double wave = v - (0.53 + 0.16 * Math.Sin(u * 5.2 - 0.8));
                double rib = Math.Exp(-wave * wave * 115.0);
                r += 34.0 * rib; g += 135.0 * rib; b += 220.0 * rib;

                double wave2 = v - (0.37 - 0.14 * Math.Cos(u * 4.4 + 0.4));
                double rib2 = Math.Exp(-wave2 * wave2 * 135.0);
                r += 150.0 * rib2; g += 72.0 * rib2; b += 225.0 * rib2;

                int idx = (y * w + x) * 3;
                bg[idx] = (float)(r > 238.0 ? 238.0 : r);
                bg[idx + 1] = (float)(g > 238.0 ? 238.0 : g);
                bg[idx + 2] = (float)(b > 248.0 ? 248.0 : b);
            }
        }
        return bg;
    }

    public static float[] BlurWallpaper(float[] bg, int w, int h, int radius) {
        float[] a = (float[])bg.Clone();
        float[] b = new float[bg.Length];
        for (int pass = 0; pass < 3; pass++) {
            BoxBlurH(a, b, w, h, radius);
            BoxBlurV(b, a, w, h, radius);
        }
        return a;
    }

    private static void RenderGlassPixel(float[] rawBg, float[] blurBg, int pw, int ph, double x, double y,
        double d, double nx, double ny, double vy, double scale,
        double bevel, double refract, double chroma,
        double tintR, double tintG, double tintB, double tintAlpha,
        double specBoost, out double rOut, out double gOut, out double bOut) {

        double edge = Clamp01(1.0 + d / bevel);
        double slope = Math.Pow(edge, 2.05);
        double disp = refract * slope;
        double ch = chroma * Math.Pow(edge, 1.45);

        double sx = x - nx * disp;
        double sy = y - ny * disp;
        double rr, gg, bb, dummy1, dummy2;
        SampleRgb(blurBg, pw, ph, sx - nx * ch, sy - ny * ch, out rr, out dummy1, out dummy2);
        SampleRgb(blurBg, pw, ph, sx, sy, out dummy1, out gg, out dummy2);
        SampleRgb(blurBg, pw, ph, sx + nx * ch, sy + ny * ch, out dummy1, out dummy2, out bb);

        if (slope > 0.04) {
            double rRaw, gRaw, bRaw;
            SampleRgb(rawBg, pw, ph, sx - nx * ch * 1.4, sy - ny * ch * 1.4, out rRaw, out dummy1, out dummy2);
            SampleRgb(rawBg, pw, ph, sx, sy, out dummy1, out gRaw, out dummy2);
            SampleRgb(rawBg, pw, ph, sx + nx * ch * 1.4, sy + ny * ch * 1.4, out dummy1, out dummy2, out bRaw);
            double crisp = 0.72 * slope;
            rr = rr * (1.0 - crisp) + rRaw * crisp;
            gg = gg * (1.0 - crisp) + gRaw * crisp;
            bb = bb * (1.0 - crisp) + bRaw * crisp;
        }

        double lum = 0.2126 * rr + 0.7152 * gg + 0.0722 * bb;
        double sat = 1.48;
        rr = lum + (rr - lum) * sat;
        gg = lum + (gg - lum) * sat;
        bb = lum + (bb - lum) * sat;

        double gr = rr * (1.0 - tintAlpha) + tintR * tintAlpha;
        double gg2 = gg * (1.0 - tintAlpha) + tintG * tintAlpha;
        double gb = bb * (1.0 - tintAlpha) + tintB * tintAlpha;

        // Subtle curved dome specular reflection on upper glass meniscus
        double dome = Math.Pow(1.0 - vy, 2.5) * (0.09 + 0.06 * specBoost);
        gr += 230.0 * dome; gg2 += 240.0 * dome; gb += 255.0 * dome;

        // Sharp iOS 27 135-deg specular rim + opposite bounce glint + dark inner thickness bevel
        double dirSpec = Clamp01((-nx - ny) * 0.707);
        double bounceSpec = Clamp01((nx + ny) * 0.707);
        double rimLine = SmoothStep(-2.1 * scale, -0.25 * scale, d);
        double innerDark = SmoothStep(-5.0 * scale, -2.0 * scale, d) * (1.0 - rimLine);

        gr *= (1.0 - 0.24 * innerDark);
        gg2 *= (1.0 - 0.24 * innerDark);
        gb *= (1.0 - 0.24 * innerDark);

        double rimWeight = rimLine * (0.16 + (0.76 + 0.14 * specBoost) * Math.Pow(dirSpec, 1.35) + 0.38 * Math.Pow(bounceSpec, 1.65));
        if (rimWeight > 0.94) rimWeight = 0.94;
        double specR = 250.0 + 5.0 * nx;
        double specG = 252.0;
        double specB = 255.0 - 10.0 * ny;
        gr = gr * (1.0 - rimWeight) + specR * rimWeight;
        gg2 = gg2 * (1.0 - rimWeight) + specG * rimWeight;
        gb = gb * (1.0 - rimWeight) + specB * rimWeight;

        // Optical chromatic aberration prismatic edge glow along glass rim
        double prism = SmoothStep(-9.0 * scale, -1.4 * scale, d) * (1.0 - SmoothStep(-1.3 * scale, 0.2 * scale, d));
        gr += prism * (Math.Max(0.0, nx) * 34.0 + Math.Max(0.0, ny) * 16.0);
        gb += prism * (Math.Max(0.0, -nx) * 38.0 + Math.Max(0.0, -ny) * 20.0);
        gg2 += prism * (Math.Abs(nx) * 8.0);

        rOut = gr; gOut = gg2; bOut = gb;
    }

    public static BitmapSource RenderScene(int width, int height, double scale,
        float[] rawBg, float[] blurBg,
        double winX, double winY, double winW, double winH, double winR,
        double cardX, double cardY, double cardW, double cardH, double cardR,
        double pathX, double pathY, double pathW, double pathH, double pathR,
        double statusX, double statusY, double statusW, double statusH, double statusR) {

        int pw = (int)Math.Round(width * scale);
        int ph = (int)Math.Round(height * scale);
        byte[] outBytes = new byte[pw * ph * 4];

        double wCx = (winX + winW * 0.5) * scale, wCy = (winY + winH * 0.5) * scale;
        double wHw = winW * 0.5 * scale, wHh = winH * 0.5 * scale, wRad = winR * scale;

        double cCx = (cardX + cardW * 0.5) * scale, cCy = (cardY + cardH * 0.5) * scale;
        double cHw = cardW * 0.5 * scale, cHh = cardH * 0.5 * scale, cRad = cardR * scale;

        double pCx = (pathX + pathW * 0.5) * scale, pCy = (pathY + pathH * 0.5) * scale;
        double pHw = pathW * 0.5 * scale, pHh = pathH * 0.5 * scale, pRad = pathR * scale;

        double sCx = (statusX + statusW * 0.5) * scale, sCy = (statusY + statusH * 0.5) * scale;
        double sHw = statusW * 0.5 * scale, sHh = statusH * 0.5 * scale, sRad = statusR * scale;

        double bevel = 18.0 * scale;
        double refract = 16.0 * scale;
        double chroma = 6.5 * scale;

        for (int y = 0; y < ph; y++) {
            for (int x = 0; x < pw; x++) {
                double dw = SdRoundedBox(x, y, wCx, wCy, wHw, wHh, wRad);
                int pIdx = (y * pw + x) * 4;
                if (dw > 18.0 * scale) {
                    outBytes[pIdx] = 0; outBytes[pIdx + 1] = 0; outBytes[pIdx + 2] = 0; outBytes[pIdx + 3] = 0;
                    continue;
                }
                if (dw > 0.5) {
                    double sh = Math.Exp(-dw / (5.8 * scale)) * 0.52;
                    outBytes[pIdx] = 0; outBytes[pIdx + 1] = 0; outBytes[pIdx + 2] = 0;
                    outBytes[pIdx + 3] = (byte)Math.Round(Clamp01(sh) * 255.0);
                    continue;
                }

                double winMask = Clamp01(0.5 - dw);
                int bIdx = (y * pw + x) * 3;
                double r = rawBg[bIdx];
                double g = rawBg[bIdx + 1];
                double b = rawBg[bIdx + 2];

                // Crisp outer glass bezel around window border
                double winRim = SmoothStep(-1.5 * scale, 0.0, dw) * (1.0 - SmoothStep(-0.3 * scale, 0.5, dw));
                if (winRim > 0.0) {
                    double nx, ny;
                    RoundedBoxNormal(x, y, wCx, wCy, wHw, wHh, wRad, out nx, out ny);
                    double spec = Math.Pow(Clamp01((-nx - ny) * 0.707 * 0.5 + 0.5), 1.8);
                    double rimAlpha = (0.16 + 0.36 * spec) * winRim;
                    r = r * (1.0 - rimAlpha) + 240.0 * rimAlpha;
                    g = g * (1.0 - rimAlpha) + 246.0 * rimAlpha;
                    b = b * (1.0 - rimAlpha) + 255.0 * rimAlpha;
                }

                // Main Liquid Glass Card
                double dc = SdRoundedBox(x, y, cCx, cCy, cHw, cHh, cRad);
                if (dc < 14.0 * scale) {
                    double cardShadow = dc > 0.0 ? Math.Exp(-dc / (5.0 * scale)) * 0.46 : 0.0;
                    r *= (1.0 - cardShadow); g *= (1.0 - cardShadow); b *= (1.0 - cardShadow);
                }
                if (dc < 0.6) {
                    double cardMask = Clamp01(0.5 - dc);
                    double nx, ny;
                    RoundedBoxNormal(x, y, cCx, cCy, cHw, cHh, cRad, out nx, out ny);
                    double vy = Clamp01((y - (cCy - cHh)) / (2.0 * cHh));
                    double gr, gg2, gb;
                    RenderGlassPixel(rawBg, blurBg, pw, ph, x, y, dc, nx, ny, vy, scale,
                        bevel, refract, chroma, 14.0, 18.0, 32.0, 0.54 + 0.10 * vy, 0.0,
                        out gr, out gg2, out gb);
                    r = r * (1.0 - cardMask) + gr * cardMask;
                    g = g * (1.0 - cardMask) + gg2 * cardMask;
                    b = b * (1.0 - cardMask) + gb * cardMask;
                }

                // Inner recessed dark Liquid Glass capsules (path bar & status bar)
                double dp = SdRoundedBox(x, y, pCx, pCy, pHw, pHh, pRad);
                double ds = SdRoundedBox(x, y, sCx, sCy, sHw, sHh, sRad);
                double dIn = dp < ds ? dp : ds;
                double iCx = dp < ds ? pCx : sCx, iCy = dp < ds ? pCy : sCy;
                double iHw = dp < ds ? pHw : sHw, iHh = dp < ds ? pHh : sHh, iRad = dp < ds ? pRad : sRad;
                if (dIn < 0.6) {
                    double m = Clamp01(0.5 - dIn);
                    double nx, ny;
                    RoundedBoxNormal(x, y, iCx, iCy, iHw, iHh, iRad, out nx, out ny);
                    double ir = r * 0.64 + 8.0 * 0.36;
                    double ig = g * 0.64 + 12.0 * 0.36;
                    double ib = b * 0.64 + 24.0 * 0.36;
                    double rim = SmoothStep(-1.5 * scale, -0.1 * scale, dIn);
                    double spec = Clamp01((-nx - ny) * 0.707 * 0.5 + 0.5);
                    double ra = rim * (0.12 + 0.28 * Math.Pow(spec, 1.5));
                    ir = ir * (1.0 - ra) + 235.0 * ra;
                    ig = ig * (1.0 - ra) + 245.0 * ra;
                    ib = ib * (1.0 - ra) + 255.0 * ra;
                    r = r * (1.0 - m) + ir * m;
                    g = g * (1.0 - m) + ig * m;
                    b = b * (1.0 - m) + ib * m;
                }

                int bi = (int)Math.Round(b); if (bi < 0) bi = 0; if (bi > 255) bi = 255;
                int gi = (int)Math.Round(g); if (gi < 0) gi = 0; if (gi > 255) gi = 255;
                int ri = (int)Math.Round(r); if (ri < 0) ri = 0; if (ri > 255) ri = 255;
                outBytes[pIdx] = (byte)bi;
                outBytes[pIdx + 1] = (byte)gi;
                outBytes[pIdx + 2] = (byte)ri;
                outBytes[pIdx + 3] = (byte)Math.Round(winMask * 255.0);
            }
        }

        var bmp = BitmapSource.Create(pw, ph, 96.0 * scale, 96.0 * scale, PixelFormats.Bgra32, null, outBytes, pw * 4);
        bmp.Freeze();
        return bmp;
    }

    public static BitmapSource RenderGlassPillAt(float[] rawBg, float[] blurBg, int sceneW, int sceneH,
        double sceneX, double sceneY, int width, int height, double scale, int variant) {
        // variant: 0=primary normal, 1=primary hover, 2=secondary normal, 3=secondary hover, 4=mini normal, 5=mini hover
        int pw = (int)Math.Round(width * scale);
        int ph = (int)Math.Round(height * scale);
        int sw = (int)Math.Round(sceneW * scale);
        int sh = (int)Math.Round(sceneH * scale);
        double offX = sceneX * scale;
        double offY = sceneY * scale;

        byte[] buf = new byte[pw * ph * 4];
        double cx = pw * 0.5, cy = ph * 0.5;
        double pad = 2.0 * scale;
        double hw = cx - pad, hh = cy - pad, rad = hh;
        bool primary = (variant == 0 || variant == 1);
        bool hover = (variant == 1 || variant == 3 || variant == 5);
        double bevel = Math.Min(13.0 * scale, hh * 0.55);

        for (int y = 0; y < ph; y++) {
            for (int x = 0; x < pw; x++) {
                double d = SdRoundedBox(x, y, cx, cy, hw, hh, rad);
                int idx = (y * pw + x) * 4;
                if (d > 2.5 * scale) {
                    buf[idx] = 0; buf[idx + 1] = 0; buf[idx + 2] = 0; buf[idx + 3] = 0;
                    continue;
                }
                if (d > 0.5) {
                    double shVal = Math.Exp(-d / (1.8 * scale)) * (primary ? 0.36 : 0.28);
                    buf[idx] = 0; buf[idx + 1] = 0; buf[idx + 2] = 0;
                    buf[idx + 3] = (byte)Math.Round(shVal * 255.0);
                    continue;
                }
                double mask = Clamp01(0.5 - d);
                double nx, ny;
                RoundedBoxNormal(x, y, cx, cy, hw, hh, rad, out nx, out ny);
                double vy = Clamp01(y / (double)ph);

                double gr, gg2, gb;
                if (primary) {
                    RenderGlassPixel(rawBg, blurBg, sw, sh, offX + x, offY + y, d, nx, ny, vy, scale,
                        bevel, 11.0 * scale, 5.5 * scale,
                        hover ? 36.0 : 18.0, hover ? 148.0 : 122.0, 252.0, hover ? 0.60 : 0.52,
                        hover ? 1.0 : 0.45, out gr, out gg2, out gb);
                } else {
                    RenderGlassPixel(rawBg, blurBg, sw, sh, offX + x, offY + y, d, nx, ny, vy, scale,
                        bevel, 10.0 * scale, 4.8 * scale,
                        hover ? 48.0 : 24.0, hover ? 56.0 : 30.0, hover ? 82.0 : 50.0, hover ? 0.46 : 0.42,
                        hover ? 0.75 : 0.25, out gr, out gg2, out gb);
                }

                int ri = (int)Math.Round(gr); if (ri < 0) ri = 0; if (ri > 255) ri = 255;
                int gi = (int)Math.Round(gg2); if (gi < 0) gi = 0; if (gi > 255) gi = 255;
                int bi = (int)Math.Round(gb); if (bi < 0) bi = 0; if (bi > 255) bi = 255;
                buf[idx] = (byte)bi;
                buf[idx + 1] = (byte)gi;
                buf[idx + 2] = (byte)ri;
                buf[idx + 3] = (byte)Math.Round(mask * 255.0);
            }
        }
        var bmp = BitmapSource.Create(pw, ph, 96.0 * scale, 96.0 * scale, PixelFormats.Bgra32, null, buf, pw * 4);
        bmp.Freeze();
        return bmp;
    }
}
'@

$script:ExpectedVersion = '2.37.0'
$script:RegionOriginal = '777e6d1cce5c93a9802d6dd47d708e330bbe1526cbc0b6a57db2b3cc0bf3023c'
$script:RegionPatched  = '6c229d0fd12f0bd97fa5d99324d1f95573ac8ed17a62746ec0731c538aff19f2'
$script:AsarOriginal   = '7781b2aa00300902a2a3e2e5f6722eedc32216c290f426b47b767c7ce8c08e5f'
$script:AsarRussian    = '161d1b44d19ae38d701c332d39b72b4d543f230c77e4f09eda719428f5d04fff'
$script:AsarPrevRussian = '6ee2b11b230b67a5284b4c4b7d21e72fb7013f507a9c06f12a0881209ba730e3'

function Get-FileSha256([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Find-DefaultAntigravity {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Antigravity'),
        (Join-Path $env:ProgramFiles 'Antigravity'),
        (Join-Path ${env:ProgramFiles(x86)} 'Antigravity')
    ) | Where-Object { $_ }
    foreach ($dir in $candidates) {
        if ((Test-Path -LiteralPath (Join-Path $dir 'Antigravity.exe')) -and
            (Test-Path -LiteralPath (Join-Path $dir 'resources\bin\language_server.exe')) -and
            (Test-Path -LiteralPath (Join-Path $dir 'resources\app.asar'))) {
            return $dir
        }
    }
    return (Join-Path $env:LOCALAPPDATA 'Programs\Antigravity')
}

function Get-BackupDir([string]$TargetApp) {
    $root = Join-Path $env:LOCALAPPDATA 'Antigravity-RU-Patcher\backups\2.37.0'
    $defaultApp = [IO.Path]::GetFullPath((Join-Path $env:LOCALAPPDATA 'Programs\Antigravity')).TrimEnd('\')
    $resolved = [IO.Path]::GetFullPath($TargetApp).TrimEnd('\')
    if ($resolved.Equals($defaultApp, [StringComparison]::OrdinalIgnoreCase)) {
        return $root
    }
    $bytes = [Text.Encoding]::UTF8.GetBytes($resolved.ToLowerInvariant())
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $hex = ([BitConverter]::ToString($sha.ComputeHash($bytes)) -replace '-', '').ToLowerInvariant().Substring(0, 12)
    } finally { $sha.Dispose() }
    return (Join-Path $root ("custom-" + $hex))
}

function Test-AppTarget([string]$TargetApp) {
    if ([string]::IsNullOrWhiteSpace($TargetApp)) {
        throw 'Укажите папку с установленным Antigravity 2.37.0.'
    }
    $exe = Join-Path $TargetApp 'Antigravity.exe'
    $server = Join-Path $TargetApp 'resources\bin\language_server.exe'
    $asar = Join-Path $TargetApp 'resources\app.asar'
    if (!(Test-Path -LiteralPath $exe) -or !(Test-Path -LiteralPath $server) -or !(Test-Path -LiteralPath $asar)) {
        throw 'В выбранной папке не найдена установка Antigravity (Antigravity.exe, resources\app.asar, language_server.exe).'
    }
    $info = (Get-Item -LiteralPath $exe).VersionInfo
    $v = '{0}.{1}.{2}' -f $info.ProductMajorPart, $info.ProductMinorPart, $info.ProductBuildPart
    if ($v -ne $script:ExpectedVersion) {
        throw "Этот выпуск предназначен для Antigravity $($script:ExpectedVersion). Найдена версия $v."
    }
    $resolvedRoot = ([IO.Path]::GetFullPath($TargetApp).TrimEnd('\') + '\').ToLowerInvariant()
    $procs = Get-CimInstance Win32_Process -Filter "Name='Antigravity.exe' OR Name='language_server.exe'" -ErrorAction SilentlyContinue
    if ($procs) {
        foreach ($p in $procs) {
            if ($p.ExecutablePath -and $p.ExecutablePath.ToLowerInvariant().StartsWith($resolvedRoot)) {
                throw 'Закройте Antigravity и нажмите кнопку ещё раз.'
            }
        }
    }
    return @{ App = $TargetApp; Exe = $exe; Server = $server; Asar = $asar }
}

function Test-WriteAccess([string[]]$Directories) {
    foreach ($dir in $Directories) {
        $probe = Join-Path $dir ('.agy-write-test-' + [guid]::NewGuid().ToString('N') + '.tmp')
        try {
            [IO.File]::WriteAllBytes($probe, [byte[]]@(1))
            Remove-Item -LiteralPath $probe -Force -ErrorAction SilentlyContinue
        } catch [UnauthorizedAccessException] {
            throw "Нет прав на запись в «$dir». Закройте Antigravity или запустите установщик от имени администратора."
        } catch {
            throw "Не удалось проверить запись в «$dir»: $($_.Exception.Message)"
        }
    }
}

function Save-Original([string]$Path, [string]$Destination, [string]$Expected, [string]$Label) {
    if (!(Test-Path -LiteralPath $Destination)) {
        if ((Get-FileSha256 $Path) -ne $Expected) {
            $fallback = Join-Path $env:LOCALAPPDATA 'Programs\Antigravity-Patches\backups\2.37.0\app.asar.original'
            if ($Label -eq 'app.asar' -and (Test-Path -LiteralPath $fallback) -and ((Get-FileSha256 $fallback) -eq $Expected)) {
                Copy-Item -LiteralPath $fallback -Destination $Destination
            } else {
                throw "Оригинал $Label для отката не найден. Переустановите Antigravity $($script:ExpectedVersion) и повторите."
            }
        } else {
            Copy-Item -LiteralPath $Path -Destination $Destination
        }
    }
    if ((Get-FileSha256 $Destination) -ne $Expected) {
        throw "Резервная копия $Label не прошла проверку целостности."
    }
}

function Replace-File([string]$Source, [string]$Destination) {
    $temp = Join-Path (Split-Path -Parent $Destination) ([guid]::NewGuid().ToString() + '.tmp')
    try {
        [IO.File]::Copy($Source, $temp, $false)
        [IO.File]::Replace($temp, $Destination, [NullString]::Value)
    } finally {
        if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue }
    }
}

function Remove-Work([string]$Path) {
    $resolved = [IO.Path]::GetFullPath($Path).TrimEnd([IO.Path]::DirectorySeparatorChar)
    $tempRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd([IO.Path]::DirectorySeparatorChar)
    if ([IO.Path]::GetDirectoryName($resolved) -ne $tempRoot) { throw 'Временная папка находится вне допустимого каталога.' }
    if (!(Test-Path -LiteralPath $resolved -PathType Container)) { return }
    $name = [IO.Path]::GetFileName($resolved)
    if ($name -notmatch '^agy-(ru|restore)-[0-9a-f-]{36}$') { throw 'Неожиданное имя временной папки.' }
    Remove-Item -LiteralPath $resolved -Recurse -Force -ErrorAction SilentlyContinue
}

function Invoke-PatchInstall([string]$TargetApp, [bool]$Russian, [string]$KitRoot) {
    $t = Test-AppTarget $TargetApp
    $server = $t.Server
    $asar = $t.Asar
    $backup = Get-BackupDir $TargetApp

    $currentRegion = Get-FileSha256 $server
    if ($currentRegion -notin @($script:RegionOriginal, $script:RegionPatched)) {
        throw 'Региональный компонент отличается от проверенной версии 2.37.0.'
    }
    $currentAsar = Get-FileSha256 $asar
    if ($Russian -and $currentAsar -notin @($script:AsarOriginal, $script:AsarRussian, $script:AsarPrevRussian)) {
        throw 'Файл интерфейса (app.asar) отличается от проверенной версии 2.37.0.'
    }

    Test-WriteAccess @((Split-Path -Parent $server), (Split-Path -Parent $asar))
    New-Item -ItemType Directory -Force -Path $backup | Out-Null

    $originalServer = Join-Path $backup 'language_server.original'
    Save-Original $server $originalServer $script:RegionOriginal 'language_server.exe'

    $originalAsar = Join-Path $backup 'app.asar.original'
    if ($Russian) {
        Save-Original $asar $originalAsar $script:AsarOriginal 'app.asar'
    }

    $work = Join-Path ([IO.Path]::GetTempPath()) ('agy-ru-' + [guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $work | Out-Null
    try {
        $stagedServer = Join-Path $work 'language_server.patched'
        $data = [IO.File]::ReadAllBytes($originalServer)
        $count = [RegionPatch]::Apply($data)
        if ($count -ne 23) { throw 'Региональный компонент не прошёл проверку (ожидалось 23 замены).' }
        [IO.File]::WriteAllBytes($stagedServer, $data)
        if ((Get-FileSha256 $stagedServer) -ne $script:RegionPatched) { throw 'Результат регионального патча не прошёл проверку.' }

        $stagedAsar = $null
        if ($Russian) {
            $nodeExe = Join-Path $KitRoot 'runtime\node.exe'
            $locSrc = Join-Path $KitRoot 'localization'
            if (!(Test-Path -LiteralPath $nodeExe) -or !(Test-Path -LiteralPath (Join-Path $locSrc 'localize.cjs'))) {
                throw 'Не найдены файлы русификатора. Полностью распакуйте ZIP-архив и повторите.'
            }
            $localizer = Join-Path $work 'localization'
            Copy-Item -LiteralPath $locSrc -Destination $localizer -Recurse
            $fakeApp = Join-Path $work 'app'
            New-Item -ItemType Directory -Force -Path (Join-Path $fakeApp 'resources') | Out-Null
            Copy-Item -LiteralPath $originalAsar -Destination (Join-Path $fakeApp 'resources\app.asar')
            $outText = & $nodeExe (Join-Path $localizer 'localize.cjs') build $fakeApp 2>&1
            if ($LASTEXITCODE -ne 0) {
                throw ("Не удалось подготовить русский перевод. " + ($outText | Out-String))
            }
            $stagedAsar = Join-Path $localizer 'backups\2.37.0\app.asar.preview'
            if ((Get-FileSha256 $stagedAsar) -ne $script:AsarRussian) { throw 'Результат сборки перевода не прошёл проверку.' }
        }

        if ((Get-FileSha256 $server) -ne $currentRegion -or (Get-FileSha256 $asar) -ne $currentAsar) {
            throw 'Файлы программы изменились во время подготовки. Повторите установку.'
        }

        $rollbackServer = Join-Path $work 'server.rollback'
        Copy-Item -LiteralPath $server -Destination $rollbackServer
        $rollbackAsar = Join-Path $work 'asar.rollback'
        if ($Russian) { Copy-Item -LiteralPath $asar -Destination $rollbackAsar }

        try {
            if ($Russian -and $currentAsar -ne $script:AsarRussian) { Replace-File $stagedAsar $asar }
            if ($currentRegion -ne $script:RegionPatched) { Replace-File $stagedServer $server }
        } catch {
            if ($Russian -and (Test-Path -LiteralPath $rollbackAsar)) { Replace-File $rollbackAsar $asar }
            Replace-File $rollbackServer $server
            throw
        }
    } finally {
        Remove-Work $work
    }

    if ($Russian) { return 'Патч региона и русский перевод установлены. Можно открыть Antigravity.' }
    if ($currentAsar -in @($script:AsarRussian, $script:AsarPrevRussian)) {
        return 'Региональный патч установлен (установленный ранее русский перевод сохранён).'
    }
    return 'Региональный патч установлен. Можно открыть Antigravity.'
}

function Invoke-PatchRestore([string]$TargetApp) {
    $t = Test-AppTarget $TargetApp
    $server = $t.Server
    $asar = $t.Asar
    $backup = Get-BackupDir $TargetApp

    $s = Get-FileSha256 $server
    if ($s -notin @($script:RegionOriginal, $script:RegionPatched)) {
        throw 'Региональный компонент отличается от проверенной версии 2.37.0.'
    }
    $a = Get-FileSha256 $asar
    if ($a -notin @($script:AsarOriginal, $script:AsarRussian, $script:AsarPrevRussian)) {
        throw 'Файл интерфейса отличается от проверенной версии 2.37.0.'
    }

    $savedServer = Join-Path $backup 'language_server.original'
    if ($s -ne $script:RegionOriginal) {
        if (!(Test-Path -LiteralPath $savedServer) -or (Get-FileSha256 $savedServer) -ne $script:RegionOriginal) {
            throw 'Исходный региональный компонент не найден в резервных копиях.'
        }
    }

    $savedAsar = Join-Path $backup 'app.asar.original'
    $restoreAsar = $false
    if ($a -ne $script:AsarOriginal) {
        if ((Test-Path -LiteralPath $savedAsar) -and (Get-FileSha256 $savedAsar) -eq $script:AsarOriginal) {
            $restoreAsar = $true
        } else {
            $fallback = Join-Path $env:LOCALAPPDATA 'Programs\Antigravity-Patches\backups\2.37.0\app.asar.original'
            if ((Test-Path -LiteralPath $fallback) -and (Get-FileSha256 $fallback) -eq $script:AsarOriginal) {
                $savedAsar = $fallback
                $restoreAsar = $true
            } else {
                throw 'Исходный файл интерфейса (app.asar) не найден в резервных копиях.'
            }
        }
    }

    if ($s -eq $script:RegionOriginal -and -not $restoreAsar) {
        return 'Оригинальные файлы Antigravity уже установлены.'
    }

    Test-WriteAccess @((Split-Path -Parent $server), (Split-Path -Parent $asar))
    $work = Join-Path ([IO.Path]::GetTempPath()) ('agy-restore-' + [guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $work | Out-Null
    try {
        Copy-Item -LiteralPath $server -Destination (Join-Path $work 'server')
        if ($restoreAsar) { Copy-Item -LiteralPath $asar -Destination (Join-Path $work 'asar') }
        try {
            if ($restoreAsar) { Replace-File $savedAsar $asar }
            if ($s -ne $script:RegionOriginal) { Replace-File $savedServer $server }
        } catch {
            if ($restoreAsar) { Replace-File (Join-Path $work 'asar') $asar }
            Replace-File (Join-Path $work 'server') $server
            throw
        }
    } finally {
        Remove-Work $work
    }
    return 'Исходные файлы Antigravity восстановлены.'
}

function Get-InstallStatus([string]$TargetApp) {
    try {
        $t = Test-AppTarget $TargetApp
        $s = Get-FileSha256 $t.Server
        $a = Get-FileSha256 $t.Asar
        $reg = if ($s -eq $script:RegionPatched) { 'патч установлен' } elseif ($s -eq $script:RegionOriginal) { 'оригинал' } else { 'неизвестный' }
        $ui = if ($a -eq $script:AsarRussian) { 'русский (актуальный)' } elseif ($a -eq $script:AsarPrevRussian) { 'русский (прежняя сборка)' } elseif ($a -eq $script:AsarOriginal) { 'оригинал' } else { 'неизвестный' }
        return @{ Ok = $true; Text = "Найдено: Antigravity 2.37.0 ($reg, интерфейс: $ui)" }
    } catch {
        return @{ Ok = $false; Text = $_.Exception.Message }
    }
}

$targetDir = if ($AppPath) { $AppPath } else { Find-DefaultAntigravity }

if ($Action -ne 'gui') {
    switch ($Action) {
        'install' { Write-Output (Invoke-PatchInstall $targetDir ([bool]$WithRussian) $PSScriptRoot) }
        'restore' { Write-Output (Invoke-PatchRestore $targetDir) }
        'status'  {
            $st = Get-InstallStatus $targetDir
            Write-Output $st.Text
            if (-not $st.Ok) { exit 1 }
        }
    }
    return
}

if ($NoGui) { return }

# Build iOS 27 Liquid Glass WPF Window
$dpiScale = 1.25
try {
    $g = [System.Drawing.Graphics]::FromHwnd([IntPtr]::Zero)
    $dpiScale = [Math]::Max(1.0, [Math]::Min(2.0, $g.DpiX / 96.0))
    $g.Dispose()
} catch {}
$renderScale = [Math]::Max(1.5, $dpiScale)

$W = 660; $H = 476
$pw = [int][Math]::Round($W * $renderScale)
$ph = [int][Math]::Round($H * $renderScale)
$rawBg = [LiquidGlassRenderer]::BuildWallpaper($pw, $ph)
$blurBg = [LiquidGlassRenderer]::BlurWallpaper($rawBg, $pw, $ph, [Math]::Max(6, [int][Math]::Round(16 * $renderScale)))

$sceneBmp = [LiquidGlassRenderer]::RenderScene($W, $H, $renderScale, $rawBg, $blurBg,
    18, 18, 624, 440, 34,
    36, 36, 588, 404, 30,
    58, 134, 544, 58, 18,
    58, 290, 544, 68, 18)

# Render each glass pill refracting the EXACT backdrop coordinates beneath it!
$btnPriNorm   = [LiquidGlassRenderer]::RenderGlassPillAt($rawBg, $blurBg, $W, $H, 58, 218, 264, 52, $renderScale, 0)
$btnPriHov    = [LiquidGlassRenderer]::RenderGlassPillAt($rawBg, $blurBg, $W, $H, 58, 218, 264, 52, $renderScale, 1)
$btnSecNorm   = [LiquidGlassRenderer]::RenderGlassPillAt($rawBg, $blurBg, $W, $H, 338, 218, 264, 52, $renderScale, 2)
$btnSecHov    = [LiquidGlassRenderer]::RenderGlassPillAt($rawBg, $blurBg, $W, $H, 338, 218, 264, 52, $renderScale, 3)
$btnMiniNorm  = [LiquidGlassRenderer]::RenderGlassPillAt($rawBg, $blurBg, $W, $H, 485, 145, 106, 36, $renderScale, 4)
$btnMiniHov   = [LiquidGlassRenderer]::RenderGlassPillAt($rawBg, $blurBg, $W, $H, 485, 145, 106, 36, $renderScale, 5)
$btnCloseNorm = [LiquidGlassRenderer]::RenderGlassPillAt($rawBg, $blurBg, $W, $H, 570, 58, 32, 32, $renderScale, 4)
$btnCloseHov  = [LiquidGlassRenderer]::RenderGlassPillAt($rawBg, $blurBg, $W, $H, 570, 58, 32, 32, $renderScale, 5)

$modeBadgeText = if ($WithRussian) { 'Патч + Русификатор' } else { 'Только патч региона' }
$subHintText = if ($WithRussian) { 'Windows x64 · Откройте папку или нажмите «УСТАНОВИТЬ»' } else { 'Windows x64 · Патч language_server без перевода' }

[xml]$xaml = @"
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="Antigravity 2.37.0 — Liquid Glass"
        Width="$W" Height="$H"
        WindowStartupLocation="CenterScreen"
        WindowStyle="None"
        AllowsTransparency="True"
        Background="Transparent"
        ResizeMode="NoResize"
        FontFamily="Segoe UI">
    <Grid Width="$W" Height="$H" UseLayoutRounding="True" SnapsToDevicePixels="True">
        <Image x:Name="SceneImg" Stretch="Fill" RenderOptions.BitmapScalingMode="HighQuality"/>
        <!-- Draggable header + window controls -->
        <Border x:Name="DragSurface" Background="Transparent" Margin="36,36,36,36" CornerRadius="30">
            <Grid Margin="22,22,22,20">
                <!-- Header Row -->
                <Grid VerticalAlignment="Top" Height="54">
                    <Grid.ColumnDefinitions>
                        <ColumnDefinition Width="Auto"/>
                        <ColumnDefinition Width="*"/>
                        <ColumnDefinition Width="Auto"/>
                    </Grid.ColumnDefinitions>
                    <Border Grid.Column="0" Width="44" Height="44" CornerRadius="14" Margin="0,2,14,0"
                            BorderThickness="1" BorderBrush="#66FFFFFF">
                        <Border.Background>
                            <LinearGradientBrush StartPoint="0,0" EndPoint="1,1">
                                <GradientStop Color="#CC2997FF" Offset="0"/>
                                <GradientStop Color="#CC5E5CE6" Offset="0.55"/>
                                <GradientStop Color="#CCBF5AF2" Offset="1"/>
                            </LinearGradientBrush>
                        </Border.Background>
                        <TextBlock Text="AG" Foreground="White" FontSize="17" FontWeight="Bold"
                                   HorizontalAlignment="Center" VerticalAlignment="Center"/>
                    </Border>
                    <StackPanel Grid.Column="1" VerticalAlignment="Center">
                        <StackPanel Orientation="Horizontal" VerticalAlignment="Center">
                            <TextBlock Text="Antigravity 2.37.0" Foreground="#F7FFFFFF" FontSize="20" FontWeight="SemiBold"/>
                            <Border Margin="10,1,0,0" Padding="10,3" CornerRadius="11"
                                    Background="#330A84FF" BorderBrush="#7764D2FF" BorderThickness="1" VerticalAlignment="Center">
                                <TextBlock Text="$modeBadgeText" Foreground="#E8F4FF" FontSize="11.5" FontWeight="SemiBold"/>
                            </Border>
                        </StackPanel>
                        <TextBlock Text="$subHintText" Foreground="#B8DCE8FF" FontSize="12" Margin="0,3,0,0"/>
                    </StackPanel>
                    <Grid Grid.Column="2" Width="32" Height="32" VerticalAlignment="Top" Cursor="Hand" x:Name="CloseBtn">
                        <Image x:Name="CloseBg" Stretch="Fill"/>
                        <TextBlock Text="✕" Foreground="#EEFFFFFF" FontSize="12.5" FontWeight="SemiBold"
                                   HorizontalAlignment="Center" VerticalAlignment="Center"/>
                    </Grid>
                </Grid>

                <!-- Path Capsule (aligned with 58,134,544,58 inside 36,36 card + 22,22 margin -> top 76) -->
                <Grid VerticalAlignment="Top" Margin="0,76,0,0" Height="58">
                    <Grid.ColumnDefinitions>
                        <ColumnDefinition Width="*"/>
                        <ColumnDefinition Width="Auto"/>
                    </Grid.ColumnDefinitions>
                    <StackPanel Grid.Column="0" VerticalAlignment="Center" Margin="16,0,10,0">
                        <TextBlock Text="ПАПКА ANTIGRAVITY" Foreground="#90B8D4FF" FontSize="10" FontWeight="Bold"/>
                        <TextBox x:Name="PathBox" Background="Transparent" BorderThickness="0"
                                 Foreground="#F4FFFFFF" CaretBrush="#64D2FF" FontSize="12.5"
                                 Padding="0,2,0,0" VerticalContentAlignment="Center"/>
                    </StackPanel>
                    <Grid Grid.Column="1" Width="106" Height="36" Margin="0,0,11,0" Cursor="Hand" x:Name="BrowseBtn">
                        <Image x:Name="BrowseBg" Stretch="Fill"/>
                        <TextBlock Text="Выбрать…" Foreground="#F5FFFFFF" FontSize="12.5" FontWeight="SemiBold"
                                   HorizontalAlignment="Center" VerticalAlignment="Center"/>
                    </Grid>
                </Grid>

                <!-- Action Pills -->
                <Grid VerticalAlignment="Top" Margin="0,158,0,0" Height="56">
                    <Grid.ColumnDefinitions>
                        <ColumnDefinition Width="*"/>
                        <ColumnDefinition Width="16"/>
                        <ColumnDefinition Width="*"/>
                    </Grid.ColumnDefinitions>
                    <Grid Grid.Column="0" Height="52" Cursor="Hand" x:Name="InstallBtn">
                        <Image x:Name="InstallBg" Stretch="Fill"/>
                        <TextBlock x:Name="InstallLabel" Text="УСТАНОВИТЬ" Foreground="#FFFFFFFF" FontSize="14.5" FontWeight="Bold"
                                   HorizontalAlignment="Center" VerticalAlignment="Center"/>
                    </Grid>
                    <Grid Grid.Column="2" Height="52" Cursor="Hand" x:Name="RestoreBtn">
                        <Image x:Name="RestoreBg" Stretch="Fill"/>
                        <TextBlock x:Name="RestoreLabel" Text="ВОССТАНОВИТЬ" Foreground="#F0FFFFFF" FontSize="14" FontWeight="SemiBold"
                                   HorizontalAlignment="Center" VerticalAlignment="Center"/>
                    </Grid>
                </Grid>

                <!-- Status Glass Footer (aligned with 58,290,544,68 -> top 232) -->
                <Grid VerticalAlignment="Top" Margin="0,232,0,0" Height="68">
                    <Grid Margin="16,10,16,10">
                        <Grid.RowDefinitions>
                            <RowDefinition Height="*"/>
                            <RowDefinition Height="Auto"/>
                        </Grid.RowDefinitions>
                        <StackPanel Orientation="Horizontal" VerticalAlignment="Center">
                            <Ellipse x:Name="StatusDot" Width="9" Height="9" Fill="#30D158" Margin="0,5,10,0" VerticalAlignment="Top"/>
                            <TextBlock x:Name="StatusText" TextWrapping="Wrap" Foreground="#F0FFFFFF" FontSize="12.5"
                                       MaxWidth="492" VerticalAlignment="Center"
                                       Text="Закройте Antigravity. Нажмите «УСТАНОВИТЬ» или «ВОССТАНОВИТЬ»."/>
                        </StackPanel>
                        <ProgressBar x:Name="BusyBar" Grid.Row="1" Height="4" Margin="0,6,0,0"
                                     IsIndeterminate="True" Visibility="Collapsed"
                                     Foreground="#5AC8FA" Background="#28FFFFFF" BorderThickness="0"/>
                    </Grid>
                </Grid>

                <!-- Subtle bottom hint -->
                <TextBlock VerticalAlignment="Bottom" HorizontalAlignment="Center" Margin="0,0,0,4"
                           Foreground="#B8DDF5FF" FontSize="11"
                           Text="Резервные копии оригиналов сохраняются автоматически · VPN может потребоваться для входа"/>
            </Grid>
        </Border>
    </Grid>
</Window>
"@

$reader = New-Object System.Xml.XmlNodeReader $xaml
$win = [Windows.Markup.XamlReader]::Load($reader)

$SceneImg = $win.FindName('SceneImg'); $SceneImg.Source = $sceneBmp
$DragSurface = $win.FindName('DragSurface')
$CloseBtn = $win.FindName('CloseBtn'); $CloseBg = $win.FindName('CloseBg'); $CloseBg.Source = $btnCloseNorm
$BrowseBtn = $win.FindName('BrowseBtn'); $BrowseBg = $win.FindName('BrowseBg'); $BrowseBg.Source = $btnMiniNorm
$InstallBtn = $win.FindName('InstallBtn'); $InstallBg = $win.FindName('InstallBg'); $InstallBg.Source = $btnPriNorm
$RestoreBtn = $win.FindName('RestoreBtn'); $RestoreBg = $win.FindName('RestoreBg'); $RestoreBg.Source = $btnSecNorm
$PathBox = $win.FindName('PathBox'); $PathBox.Text = $targetDir
$StatusDot = $win.FindName('StatusDot')
$StatusText = $win.FindName('StatusText')
$BusyBar = $win.FindName('BusyBar')

function Set-GlassButtonBehavior($btn, $bgImg, $normBmp, $hovBmp) {
    $btn.Add_MouseEnter({ if ($btn.IsEnabled) { $bgImg.Source = $hovBmp } }.GetNewClosure())
    $btn.Add_MouseLeave({ $bgImg.Source = $normBmp }.GetNewClosure())
}
Set-GlassButtonBehavior $CloseBtn $CloseBg $btnCloseNorm $btnCloseHov
Set-GlassButtonBehavior $BrowseBtn $BrowseBg $btnMiniNorm $btnMiniHov
Set-GlassButtonBehavior $InstallBtn $InstallBg $btnPriNorm $btnPriHov
Set-GlassButtonBehavior $RestoreBtn $RestoreBg $btnSecNorm $btnSecHov

$DragSurface.Add_MouseLeftButtonDown({
    if ($_.OriginalSource -isnot [System.Windows.Controls.TextBox]) {
        try { $win.DragMove() } catch {}
    }
})
$CloseBtn.Add_MouseLeftButtonUp({ $win.Close() })

function Update-LiveStatus {
    $st = Get-InstallStatus $PathBox.Text.Trim()
    if ($st.Ok) {
        $StatusDot.Fill = [System.Windows.Media.BrushConverter]::new().ConvertFromString('#30D158')
        $StatusText.Text = $st.Text + '. Закройте Antigravity перед изменением.'
    } else {
        $StatusDot.Fill = [System.Windows.Media.BrushConverter]::new().ConvertFromString('#FF9F0A')
        $StatusText.Text = $st.Text
    }
}
Update-LiveStatus

$BrowseBtn.Add_MouseLeftButtonUp({
    if (-not $BrowseBtn.IsEnabled) { return }
    $dlg = New-Object System.Windows.Forms.OpenFileDialog
    $dlg.Title = 'Выберите Antigravity.exe в папке установки'
    $dlg.Filter = 'Antigravity (Antigravity.exe)|Antigravity.exe'
    $dlg.FileName = 'Antigravity.exe'
    if (Test-Path -LiteralPath $PathBox.Text.Trim()) { $dlg.InitialDirectory = $PathBox.Text.Trim() }
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
        $PathBox.Text = Split-Path -Parent $dlg.FileName
        Update-LiveStatus
    }
})

$script:Worker = $null
$script:Timer = New-Object System.Windows.Threading.DispatcherTimer
$script:Timer.Interval = [TimeSpan]::FromMilliseconds(80)

function Set-Busy([bool]$busy) {
    $InstallBtn.IsEnabled = -not $busy
    $RestoreBtn.IsEnabled = -not $busy
    $BrowseBtn.IsEnabled = -not $busy
    $PathBox.IsReadOnly = $busy
    $InstallBtn.Opacity = if ($busy) { 0.65 } else { 1.0 }
    $RestoreBtn.Opacity = if ($busy) { 0.65 } else { 1.0 }
    $BusyBar.Visibility = if ($busy) { 'Visible' } else { 'Collapsed' }
}

$script:Timer.Add_Tick({
    if ($null -eq $script:Worker -or -not $script:Worker.Handle.IsCompleted) { return }
    $script:Timer.Stop()
    $w = $script:Worker
    $script:Worker = $null
    Set-Busy $false
    try {
        $out = $w.Ps.EndInvoke($w.Handle)
        $msg = ($out | Select-Object -Last 1)
        if ([string]::IsNullOrWhiteSpace($msg)) { $msg = 'Операция завершена.' }
        $StatusDot.Fill = [System.Windows.Media.BrushConverter]::new().ConvertFromString('#30D158')
        $StatusText.Text = $msg
        [void][System.Windows.Forms.MessageBox]::Show($msg, 'Готово', 'OK', 'Information')
    } catch {
        $errMsg = $_.Exception.InnerException.Message
        if ([string]::IsNullOrWhiteSpace($errMsg)) { $errMsg = $_.Exception.Message }
        $StatusDot.Fill = [System.Windows.Media.BrushConverter]::new().ConvertFromString('#FF453A')
        $StatusText.Text = $errMsg
        [void][System.Windows.Forms.MessageBox]::Show($errMsg, 'Не удалось выполнить действие', 'OK', 'Warning')
    } finally {
        $w.Ps.Dispose()
        $w.Pool.Close()
        $w.Pool.Dispose()
    }
})

function Start-Action([bool]$rollback) {
    if ($null -ne $script:Worker) { return }
    $chosen = $PathBox.Text.Trim()
    Set-Busy $true
    $StatusDot.Fill = [System.Windows.Media.BrushConverter]::new().ConvertFromString('#64D2FF')
    $StatusText.Text = if ($rollback) { 'Восстановление исходных файлов…' } elseif ($WithRussian) { 'Проверка файлов и сборка русского перевода…' } else { 'Применение регионального патча…' }

    $pool = [RunspaceFactory]::CreateRunspacePool(1, 1)
    $pool.Open()
    $ps = [PowerShell]::Create()
    $ps.RunspacePool = $pool
    [void]$ps.AddScript({
        param($scriptFile, $dir, $ru, $doRestore)
        $ErrorActionPreference = 'Stop'
        $act = if ($doRestore) { 'restore' } else { 'install' }
        & $scriptFile -Action $act -AppPath $dir -WithRussian:$ru
    }).AddArgument($PSCommandPath).AddArgument($chosen).AddArgument([bool]$WithRussian).AddArgument($rollback)

    $handle = $ps.BeginInvoke()
    $script:Worker = @{ Ps = $ps; Pool = $pool; Handle = $handle }
    $script:Timer.Start()
}

$InstallBtn.Add_MouseLeftButtonUp({ Start-Action $false })
$RestoreBtn.Add_MouseLeftButtonUp({ Start-Action $true })

[void]$win.ShowDialog()

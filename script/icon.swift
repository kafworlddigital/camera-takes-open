import AppKit

// Companion to Spoken Notes. The left bar uses the exact weight and position
// of the first sound bar. The next three become a frame, and the last a lens.
let folder = CommandLine.arguments.dropFirst().first ?? "Camera.iconset"
try FileManager.default.createDirectory(atPath: folder, withIntermediateDirectories: true)
let sky = NSColor(srgbRed: 156/255, green: 203/255, blue: 1, alpha: 1)
let ink = NSColor(srgbRed: 18/255, green: 22/255, blue: 28/255, alpha: 1)
let red = NSColor(srgbRed: 219/255, green: 33/255, blue: 21/255, alpha: 1)

func mark(_ size: Int) {
    func block(_ x: CGFloat, _ w: CGFloat, _ h: CGFloat, _ r: CGFloat) {
        NSBezierPath(roundedRect: NSRect(x:x, y:515-h/2, width:w, height:h),
                     xRadius:r, yRadius:r).fill()
    }
    sky.setFill()
    NSBezierPath(roundedRect:NSRect(x:76, y:76, width:872, height:872), xRadius:208, yRadius:208).fill()
    ink.setFill()
    block(185,72,282,36)
    block(292,248,358,60)
    let lens = NSBezierPath()
    lens.move(to: NSPoint(x:576,y:468))
    lens.curve(to:NSPoint(x:593,y:434), controlPoint1:NSPoint(x:576,y:452), controlPoint2:NSPoint(x:581,y:443))
    lens.line(to: NSPoint(x:647,y:395))
    lens.curve(to:NSPoint(x:685,y:415), controlPoint1:NSPoint(x:670,y:378), controlPoint2:NSPoint(x:685,y:386))
    lens.line(to: NSPoint(x:685,y:615))
    lens.curve(to:NSPoint(x:647,y:635), controlPoint1:NSPoint(x:685,y:644), controlPoint2:NSPoint(x:670,y:652))
    lens.line(to: NSPoint(x:593,y:596))
    lens.curve(to:NSPoint(x:576,y:562), controlPoint1:NSPoint(x:581,y:587), controlPoint2:NSPoint(x:576,y:578))
    lens.close()
    lens.fill()

    sky.setFill()
    // Leave extra sky through the triangle when it is only a couple of pixels wide.
    let play = NSBezierPath()
    play.move(to:NSPoint(x:351,y:446))
    play.curve(to:NSPoint(x:374,y:433), controlPoint1:NSPoint(x:351,y:429), controlPoint2:NSPoint(x:360,y:425))
    play.line(to:NSPoint(x:485,y:500))
    play.curve(to:NSPoint(x:485,y:530), controlPoint1:NSPoint(x:502,y:510), controlPoint2:NSPoint(x:502,y:520))
    play.line(to:NSPoint(x:374,y:597))
    play.curve(to:NSPoint(x:351,y:584), controlPoint1:NSPoint(x:360,y:605), controlPoint2:NSPoint(x:351,y:601))
    play.close()
    if size <= 32 {
        var scale=AffineTransform()
        scale.translate(x:416,y:515)
        scale.scale(1.10)
        scale.translate(x:-416,y:-515)
        play.transform(using:scale)
    }
    play.fill()
    red.setFill()
    NSBezierPath(ovalIn:NSRect(x:721,y:444,width:142,height:142)).fill()
}
for points in [16,32,128,256,512] {
    for density in [1,2] {
        let n=points*density
        let rep=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:n,pixelsHigh:n,bitsPerSample:8,
            samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current=NSGraphicsContext(bitmapImageRep:rep)
        let transform=NSAffineTransform()
        transform.scale(by:CGFloat(n)/1024)
        transform.concat()
        mark(n)
        NSGraphicsContext.restoreGraphicsState()
        let name="icon_\(points)x\(points)" + (density==2 ? "@2x" : "") + ".png"
        let url=URL(fileURLWithPath:folder).appendingPathComponent(name)
        try rep.representation(using:.png,properties:[:])!.write(to:url)
    }
}

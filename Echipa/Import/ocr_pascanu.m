#import <AppKit/AppKit.h>
#import <PDFKit/PDFKit.h>
#import <Vision/Vision.h>
#import <CoreML/CoreML.h>

static void salveaza(NSString *text, NSString *folder, NSString *nume) {
    NSError *eroare = nil;
    if (![text writeToFile:[folder stringByAppendingPathComponent:nume]
               atomically:YES encoding:NSUTF8StringEncoding error:&eroare]) {
        fprintf(stderr, "%s\n", eroare.description.UTF8String);
        exit(1);
    }
}

static NSArray<VNRecognizedTextObservation *> *recunoaste(PDFPage *pagina, BOOL dreapta) {
    NSImage *imagine = [pagina thumbnailOfSize:NSMakeSize(2400, 3400) forBox:kPDFDisplayBoxMediaBox];
    CGImageRef scan = [imagine CGImageForProposedRect:NULL context:nil hints:nil];
    if (!scan || CGImageGetWidth(scan) <= CGImageGetHeight(scan)) {
        fprintf(stderr, "Se așteaptă o deschidere scanată în format peisaj.\n");
        exit(1);
    }
    const size_t latime = CGImageGetWidth(scan);
    const size_t inaltime = CGImageGetHeight(scan);
    const size_t mijloc = latime * .515;
    CGRect zona = dreapta ? CGRectMake(mijloc, 0, latime - mijloc, inaltime)
                          : CGRectMake(0, 0, mijloc, inaltime);
    CGImageRef decupaj = CGImageCreateWithImageInRect(scan, zona);
    if (!decupaj) {
        fprintf(stderr, "Decuparea paginii a eșuat.\n");
        exit(1);
    }
    __block NSError *eroareCerere = nil;
    VNRecognizeTextRequest *cerere = [[VNRecognizeTextRequest alloc]
        initWithCompletionHandler:^(VNRequest *rezultat, NSError *eroare) {
            eroareCerere = eroare;
        }];
    cerere.recognitionLevel = VNRequestTextRecognitionLevelAccurate;
    cerere.recognitionLanguages = @[@"ro-RO", @"en-US"];
    cerere.usesLanguageCorrection = YES;
    NSDictionary *etape = [cerere supportedComputeStageDevicesAndReturnError:NULL];
    for (VNComputeStage etapa in etape) {
        for (id<MLComputeDeviceProtocol> dispozitiv in etape[etapa]) {
            if ([dispozitiv isKindOfClass:[MLCPUComputeDevice class]]) {
                [cerere setComputeDevice:dispozitiv forComputeStage:etapa];
                break;
            }
        }
    }
    VNImageRequestHandler *motor = [[VNImageRequestHandler alloc] initWithCGImage:decupaj options:@{}];
    NSError *eroare = nil;
    if (![motor performRequests:@[cerere] error:&eroare]) {
        CGImageRelease(decupaj);
        fprintf(stderr, "Vision: %s\n", (eroare ?: eroareCerere).description.UTF8String ?:
                "recunoașterea nu a pornit și API-ul nu a furnizat un cod de eroare");
        exit(1);
    }
    CGImageRelease(decupaj);
    return cerere.results;
}

static NSRegularExpression *semne_numerice(void) {
    static NSRegularExpression *numeric;
    if (!numeric) {
        numeric = [NSRegularExpression
            regularExpressionWithPattern:@"[\\p{Nd}⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉⁺⁻₊₋±×÷=<>≤≥%‰°µμ^]|\\b[IVXLCDM]{2,}\\b|\\b(?:XX|XY|XO|KCl|NaCl|CO₂|CO2)\\b"
            options:0 error:NULL];
    }
    return numeric;
}

static void pagina_ocr(PDFDocument *carte, NSUInteger pdf, NSInteger tipar, BOOL dreapta,
                       NSString *nume, NSString *folder, NSFileHandle *semnalari) {
    NSArray *rezultate = recunoaste([carte pageAtIndex:pdf-1], dreapta);
    NSRegularExpression *numeric = semne_numerice();
    NSMutableArray *linii = [NSMutableArray array];
    NSMutableString *semnal = [NSMutableString string];
    BOOL gasitNumar = NO;
    for (VNRecognizedTextObservation *observatie in rezultate) {
        VNRecognizedText *candidat = [observatie topCandidates:1].firstObject;
        if (!candidat.string.length) continue;
        NSString *linie = candidat.string.precomposedStringWithCanonicalMapping;
        [linii addObject:linie];
        BOOL subsol = CGRectGetMaxY(observatie.boundingBox) < .12;
        if (tipar > 0 && subsol && [linie isEqualToString:[@(tipar) stringValue]]) {
            gasitNumar = YES;
            continue;
        }
        BOOL cifra = [numeric firstMatchInString:linie options:0 range:NSMakeRange(0, linie.length)] != nil;
        if (cifra || candidat.confidence < .80) {
            [semnal appendFormat:@"%@\t%lu\t%lu\t%.2f\t%@\t%@\n", nume, pdf, linii.count,
               candidat.confidence, cifra ? @"cifră/formulă/exponent" : @"încredere scăzută",
               [linie stringByReplacingOccurrencesOfString:@"\t" withString:@" "]];
        }
    }
    if (!linii.count || (tipar >= 3 && !gasitNumar)) {
        [semnal appendFormat:@"%@\t%lu\t0\t\t%@\t\n", nume, pdf,
            linii.count ? @"numărul tipărit nu a fost recunoscut în subsol" : @"Vision nu a găsit text"];
    }
    salveaza([[linii componentsJoinedByString:@"\n"] stringByAppendingString:@"\n"], folder, nume);
    [semnalari writeData:[semnal dataUsingEncoding:NSUTF8StringEncoding]];
    printf("%s PDF %lu: %lu linii\n", nume.UTF8String, pdf, linii.count);
}

static void pagina_pdf24(PDFDocument *carte, NSUInteger pdf, NSInteger tipar, NSString *nume,
                         NSString *folder, NSFileHandle *semnalari) {
    NSString *text = ([carte pageAtIndex:pdf-1].string ?: @"").precomposedStringWithCanonicalMapping;
    text = [text stringByReplacingOccurrencesOfString:@"\r\n" withString:@"\n"];
    text = [text stringByReplacingOccurrencesOfString:@"\r" withString:@"\n"];
    text = [text stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceAndNewlineCharacterSet]];
    salveaza([text stringByAppendingString:@"\n"], folder, nume);
    NSMutableString *semnal = [NSMutableString string];
    NSArray<NSString *> *linii = [text componentsSeparatedByString:@"\n"];
    NSRegularExpression *numeric = semne_numerice();
    for (NSUInteger i = 0; i < linii.count; i++) {
        NSString *linie = linii[i];
        if (tipar > 0 && i == linii.count-1 && [linie isEqualToString:[@(tipar) stringValue]]) continue;
        if ([numeric firstMatchInString:linie options:0 range:NSMakeRange(0, linie.length)] ||
            [linie containsString:@"�"]) {
            [semnal appendFormat:@"%@\t%lu\t%lu\t\tPDF24 · cifră/formulă/exponent sau caracter incert\t%@\n",
             nume, pdf, i+1, [linie stringByReplacingOccurrencesOfString:@"\t" withString:@" "]];
        }
    }
    if (!text.length || (tipar >= 3 && ![linii.lastObject isEqualToString:[@(tipar) stringValue]])) {
        [semnal appendFormat:@"%@\t%lu\t0\t\t%@\t\n", nume, pdf, text.length ?
            @"PDF24 · numărul tipărit nu a fost recunoscut la finalul textului" : @"PDF24 · strat fără text"];
    }
    [semnalari writeData:[semnal dataUsingEncoding:NSUTF8StringEncoding]];
    printf("%s PDF %lu: %lu linii (PDF24)\n", nume.UTF8String, pdf, linii.count);
}

int main(int argc, char **argv) {
    @autoreleasepool {
        BOOL pdf24 = argc >= 2 && [@(argv[1]) isEqualToString:@"--pdf24"];
        if ((pdf24 && argc != 4) || (!pdf24 && argc != 3 && argc != 4)) {
            fprintf(stderr, "Utilizare: ocr_pascanu CARTE.pdf FOLDER [FOLDER_COMPARATIE]\n"
                            "           ocr_pascanu --pdf24 CARTE.pdf FOLDER\n");
            return 2;
        }
        PDFDocument *carte = [[PDFDocument alloc] initWithURL:[NSURL fileURLWithPath:@(argv[pdf24 ? 2 : 1])]];
        if (carte.pageCount != 170) {
            fprintf(stderr, "Numerotarea este pentru scanarea Pașcanu cu 170 de pagini PDF.\n");
            return 2;
        }
        NSString *folder = @(argv[pdf24 ? 3 : 2]);
        salveaza(@"fișier\tPDF\tlinie\tîncredere\tmotiv\tfragment\n", folder, @"Semnalari.tsv");
        NSFileHandle *semnalari = [NSFileHandle fileHandleForWritingAtPath:
                                   [folder stringByAppendingPathComponent:@"Semnalari.tsv"]];
        [semnalari seekToEndOfFile];
        if (pdf24) {
            pagina_pdf24(carte, 1, 0, @"Titlu.txt", folder, semnalari);
            pagina_pdf24(carte, 2, 0, @"Caseta editoriala.txt", folder, semnalari);
        } else {
            pagina_ocr(carte, 1, 0, YES, @"Titlu.txt", folder, semnalari);
            pagina_ocr(carte, 2, 0, NO, @"Caseta editoriala.txt", folder, semnalari);
        }
        for (NSInteger p = 1; p <= 166; p++) {
            @autoreleasepool {
                NSString *nume = [NSString stringWithFormat:@"p-%03ld.txt", p];
                if (pdf24) {
                    pagina_pdf24(carte, p+3, p, nume, folder, semnalari);
                    continue;
                }
                pagina_ocr(carte, p+3, p, p % 2, nume, folder, semnalari);
                if (argc == 4 && (p == 23 || p == 41 || p == 134)) {
                    salveaza([carte pageAtIndex:p+2].string ?: @"", @(argv[3]), nume);
                }
            }
        }
        [semnalari closeFile];
    }
}

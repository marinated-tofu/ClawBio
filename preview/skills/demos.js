/* One animated demo per skill.
   D(name, what the person asks Claude, input they hand over, steps the skill runs, [visual, settings], the answer in one line)
   Values inside the demos are illustrative unless the skill's own docs give them. */
window.DEMOS={};
function D(n,ask,file,steps,w,res){window.DEMOS[n]={ask,file,steps,w,res}}

/* ---------- personal genomes ---------- */
D('pharmgx-reporter','Which of my medicines might my genes affect?','my_23andme.txt',['Read 31 drug-related SNPs','Call star alleles in 12 genes','Map to metaboliser status','Match 51 drugs to CPIC guidance'],
 ['cards',{items:[['Clopidogrel','AVOID','CYP2C19 poor metaboliser'],['Codeine','CAUTION','CYP2D6 intermediate'],['Warfarin','CAUTION','CYP2C9 *1/*3, VKORC1 A/G'],['Simvastatin','STANDARD','SLCO1B1 normal function'],['Omeprazole','STANDARD','CYP2C19 guidance applied']]}],'A drug-by-drug card: standard, caution or avoid, each tied to a CPIC guideline.');
D('nutrigx','What does my DNA say about my diet?','ancestry_dna.txt',['Find nutrition-related SNPs','Score each nutrient pathway','Turn scores into guidance'],
 ['bars',{items:[['Folate (MTHFR)',72],['Caffeine (CYP1A2)',64],['Lactose (MCM6)',20],['Vitamin D (GC)',55],['Omega-3 (FADS1)',38],['Saturated fat (APOA2)',47]],unit:'/100',hl:0}],'A nutrition report with a radar chart and a gene by nutrient heatmap.');
D('gwas-prs','What is my polygenic risk score for type 2 diabetes?','my_23andme.txt',['Fetch PGS Catalog weights for the trait','Match the score\'s variants in the file','Sum the weighted alleles'],
 ['curve',{kind:'dist',mark:.78,label:'Your score'}],'A raw score placed on a reference distribution. Show the percentile only after the applicability gate.');
D('just-prs-mcp','Score my whole genome for the traits with strong evidence.','genome.vcf.gz',['Start the pinned just-prs MCP server','Check marker coverage per score','Keep only reliable scores'],
 ['table',{cols:['Trait','Coverage','Percentile','Reliable'],rows:[['Coronary artery disease','96%','71st','Yes'],['Type 2 diabetes','94%','58th','Yes'],['Breast cancer','61%','not shown','No'],['Atrial fibrillation','92%','83rd','Yes']],hl:[2]}],'Evidence-aware scores: absolute risk only where coverage and calibration are good enough.');
D('prs-applicability-gate','Is this risk score valid for this person?','prs_gate_input.json',['Check the score\'s development ancestry','Check marker coverage and integrity','Run 12 ordered rules'],
 ['gate',{rules:[['Trait matches the score','met'],['Markers present: 94%','met'],['Ancestry within calibration','not met'],['Absolute risk requested','never']],out:'RAW_ONLY'}],'SUPPORTED, RAW_ONLY or ABSTAIN, with reason codes and the full rule trace.');
D('prs-abstain','Should we show this person\'s percentile?','prs_results.json',['Project the person onto reference PCs','Measure distance to the reference cloud','Decide: show or withhold'],
 ['pca',{groups:['Reference (EUR)','AFR','EAS'],hl:'This person',far:true}],'Percentile withheld: the person sits too far from the score\'s reference population.');
D('ancestry-risk-profiler','How does my ancestry change my disease risk estimates?','my_23andme.txt',['Infer super-population from ancestry markers','Abstain if fewer than 30 informative markers','Compare ancestry-specific odds ratios with European ones'],
 ['forest',{items:[['Type 2 diabetes',1.32,1.1,1.6],['Prostate cancer',1.48,1.2,1.8],['Asthma',0.94,0.8,1.1],['Lupus',1.71,1.3,2.2]]}],'An Ancestry Elevation Score per condition, labelled exploratory.');
D('genome-compare','How similar is my genome to George Church\'s?','my_23andme.txt',['Match shared SNPs with PGP-1','Compute identity by state','Estimate continental ancestry mix'],
 ['donut',{items:[['European',62],['East Asian',18],['South Asian',12],['African',8]],centre:'IBS 0.71'}],'Genome similarity plus an ancestry composition chart.');
D('profile-report','Put all my genetic results into one report.','patient_profile.json',['Collect PharmGx, NutriGx and PRS results','Merge into one profile','Write the summary pages'],
 ['doc',{title:'Your Genomic Profile',secs:['Medicines and your genes','Nutrition','Polygenic risk','Ancestry','What this report cannot tell you']}],'One personal genomic profile, with every section traced to the skill that made it.');
D('drug-photo','Is this pill right for me? [photo]','pill_photo.jpg',['Identify the medicine from the photo','Look up the drug in PharmGx single-drug mode','Combine with the genotype file'],
 ['cards',{items:[['Sertraline 50 mg','CAUTION','CYP2C19 poor metaboliser: consider lower start dose']]}],'A one-drug dosage card: standard, caution, avoid or insufficient data.');
D('claw-methylation-cycle','Score my methylation cycle genes.','raw_genotypes.txt',['Read the 9-gene methylation panel','Score enzyme activity per gene','Check compound heterozygosity'],
 ['bars',{items:[['MTHFR',45],['MTRR',70],['MTR',88],['COMT',60],['CBS',92],['BHMT',80]],unit:'% activity',hl:0}],'Enzyme activity per gene and priority recommendations. MTHFR compound heterozygosity is flagged for clinical review.');
D('clinical-variant-prioritizer','Do I carry anything clinically actionable?','wgs_genotypes.tsv',['Screen against OMIM, ACMG-SF and cancer panels','Look up ClinVar status','Sort by inheritance and zygosity'],
 ['cards',{items:[['BRCA2 c.5946del','ACTIONABLE','Heterozygous, pathogenic'],['CFTR F508del','CARRIER','Heterozygous, recessive'],['MYBPC3 R502W','UNCERTAIN','Conflicting reports'],['HFE C282Y','CARRIER','Heterozygous']]}],'Findings sorted into actionable, affected, carrier, uncertain and benign, each with a plain reason.');
D('wgs-prs','Take my raw genome reads to polygenic scores.','sample_R1/R2.fastq.gz',['Call variants with nf-core/sarek','QC the VCF','Score with gwas-prs'],
 ['flow',{nodes:['FASTQ','sarek','VCF QC','PRS','Report']}],'A VCF QC summary and a PRS report from raw reads.');

/* ---------- clinical interpretation ---------- */
D('clinical-variant-reporter','Classify the variants in this exome.','proband.vep.vcf',['Apply 28 ACMG/AMP criteria','Combine evidence with the 2015 rules','Screen ACMG SF v3.2 genes'],
 ['acmg',{gene:'BRCA1 c.68_69del',codes:[['PVS1','Very strong'],['PM2','Supporting'],['PP4','Supporting']],cls:3}],'Each variant gets one of five classes with its evidence trail.');
D('cnv-acmg-classifier','Is this deletion pathogenic?','cnv_calls.tsv',['Score genomic content (section 2)','Score gene overlap and dosage','Sum points across 5 sections'],
 ['points',{secs:[['1. Genomic content',0.0],['2. Dosage-sensitive genes',0.9],['3. Gene count',0.0],['4. Literature and cases',0.15],['5. Inheritance',0.0]],total:1.05}],'Total 1.05 points: Pathogenic (0.99 or above), with points shown per section.');
D('variant-annotation','Annotate and rank these variants.','sample.vcf',['Query Ensembl VEP','Add ClinVar and gnomAD','Rank into priority tiers'],
 ['table',{cols:['Variant','Gene','Consequence','ClinVar','Tier'],rows:[['17:43094464 del','BRCA1','frameshift','Pathogenic','1'],['7:117559590 del','CFTR','inframe del','Pathogenic','1'],['2:47403191 G>A','MSH2','missense','VUS','2'],['1:155235252 C>T','GBA1','synonymous','Benign','4']],hl:[0,1]}],'An annotated table and a ranked report, top tier first.');
D('vcf-annotator','What is the impact of each variant?','sample.vcf',['Annotate with VEP','Add ClinVar and gnomAD','Sort by impact'],
 ['bars',{items:[['HIGH',4],['MODERATE',37],['LOW',112],['MODIFIER',845]],unit:'variants',hl:0}],'An impact-ranked report from HIGH to MODIFIER.');
D('igv-validator','Are these tumour calls real?','calls.vcf + tumour.bam',['Count read support per variant','Compare tumour and normal','Take one IGV snapshot per call'],
 ['pileup',{}],'A review page with a screenshot per call and an artefact flag where the reads disagree.');
D('clinpgx','What do the guidelines say about CYP2D6 and tamoxifen?','gene: CYP2D6, drug: tamoxifen',['Query ClinPGx','Pull CPIC guideline and FDA label','Collect clinical annotations'],
 ['table',{cols:['Source','Finding','Level'],rows:[['CPIC','Poor metabolisers: consider an aromatase inhibitor','A'],['FDA label','Pharmacogenomic information section','Info'],['Clinical annotation','Reduced endoxifen in poor metabolisers','1A']]}],'A gene and drug lookup with guideline level and source.');
D('hla-typing','What are my HLA alleles?','exome.vcf',['Read the HLA region','Match against allele references','Report two alleles per gene'],
 ['table',{cols:['Gene','Allele 1','Allele 2'],rows:[['HLA-A','02:01','24:02'],['HLA-B','57:01','35:01'],['HLA-C','06:02','04:01']],hl:[1]}],'An HLA report (scaffold: thresholds still to be set).');
D('rare-disease-rnaseq','Which genes are switched off in this child\'s blood?','counts.tsv + controls',['Normalise against the control panel','Score each gene\'s outlier z','Keep dosage-sensitive disease genes'],
 ['outlier',{gene:'MECP2',z:-5.8}],'A ranked list of expression outliers in disease genes.');
D('rare-high-impact-variants','How many rare loss-of-function variants do I carry?','annotated.vcf',['Keep carried variants','Keep loss-of-function consequences','Keep documented-rare frequency only'],
 ['bars',{items:[['Stop gained',6],['Frameshift',4],['Splice donor/acceptor',3],['Unknown frequency (not counted)',9]],unit:'variants',hl:3}],'Counts by consequence and frequency. Unknown frequency is never called rare.');
D('wes-clinical-report-en','Turn this exome report into a clinical PDF.','wes_report.md',['Parse sections 1 to 7','Lay out findings and PGx alerts','Render the PDF'],
 ['doc',{title:'Whole Exome Sequencing Report',secs:['Summary of findings','Pathogenic variants','Pharmacogenomic alerts','Recommended follow-up','Methods and limitations']}],'A professional English clinical PDF.');
D('wes-clinical-report-es','Genera el informe clínico en español.','wes_report.md',['Parse the English report','Translate with the medical glossary','Render the Spanish PDF'],
 ['doc',{title:'Informe de secuenciación del exoma',secs:['Resumen de hallazgos','Variantes patogénicas','Alertas farmacogenómicas','Seguimiento recomendado','Métodos y limitaciones']}],'The same clinical PDF, in Spanish.');

/* ---------- drugs and trials ---------- */
D('clinical-trial-finder','Find recruiting trials for EGFR exon 19 lung cancer.','condition + gene: NSCLC, EGFR',['Search ClinicalTrials.gov','Search the EU register','Remove duplicates, export FHIR'],
 ['funnel',{steps:[['Recruiting NSCLC + EGFR',294],['Treatment trials',256],['After a third-generation EGFR drug',49],['With a UK site',7]]}],'A de-duplicated trial list, CSV and a FHIR R4 bundle. Real counts, 20 Dec 2026.');
D('target-validation-scorer','Is KRAS G12D a good target for pancreatic cancer?','target + disease',['Score 5 evidence areas','Apply safety penalties','Decide GO or NO-GO'],
 ['gauge',{v:78,label:'GO',items:[['Genetics',18],['Expression',16],['Tractability',14],['Clinical',17],['Literature',13]]}],'A 0 to 100 score with a GO or NO-GO decision and its evidence trail.');
D('drug-repurposing-screen','Which approved drugs kill this cancer selectively?','viability_screen/',['Plate QC (SSMD)','Fit dose-response curves','Rank selective hits'],
 ['curve',{kind:'dose',series:['Drug A','Drug B','Drug C']}],'A ranked repurposing table with selectivity and biomarkers.');
D('crispr-screen-triage','Which genes does this cell line depend on?','guide_counts.csv',['Normalise guide counts','Score each gene with one fixed formula','Rank the hits'],
 ['rank',{items:['MYC','KRAS','PCNA','RPL11','POLR2A','CDK1'],hl:1}],'A ranked gene list from a transparent, deterministic score.');
D('omics-target-evidence-mapper','Gather the evidence on target PCSK9.','gene: PCSK9',['UniProt and Open Targets','PubMed and trials','Merge into one evidence file'],
 ['network',{centre:'PCSK9',nodes:['UniProt','Open Targets','PubMed','Trials','GTEx','Tractability']}],'One evidence JSON and a report for research triage.');

/* ---------- GWAS and causal ---------- */
D('gwas-pipeline','Run a GWAS on my cohort for LDL cholesterol.','cohort.pgen + pheno.tsv',['PLINK2 QC','REGENIE step 1 and 2','Plot Manhattan and QQ'],
 ['manhattan',{peaks:[1,2,19]}],'Summary statistics, lead variants and Manhattan and QQ plots.');
D('gwas-lookup','What is known about rs429358?','rsID: rs429358',['Query 8 databases at once','GWAS Catalog, Open Targets, PheWebs, GTEx','Merge into one report'],
 ['network',{centre:'rs429358',nodes:['GWAS Catalog','Open Targets','UKB PheWeb','FinnGen','BBJ','GTEx','dbSNP','Ensembl']}],'A unified association report: Alzheimer\'s, LDL and more, with sources.');
D('fine-mapping','Which variant in this locus is causal?','locus_sumstats.tsv + LD',['Run SuSiE','Build 95% credible sets','Compute PIPs'],
 ['pip',{}],'Credible sets with each variant\'s posterior inclusion probability.');
D('mendelian-randomisation','Does LDL cause heart disease?','harmonised_instruments.json',['IVW, Egger, weighted median and mode','Heterogeneity and pleiotropy checks','Leave-one-out'],
 ['mr',{}],'Causal estimates from four methods, four plots and a STROBE-MR report.');
D('gwas-sumstats-harmonize','Make these three GWAS files line up.','regenie.txt, plink.glm, metal.tbl',['Detect each format','Align alleles to one reference','Count every dropped variant'],
 ['funnel',{steps:[['Variants read',9204511],['Alleles aligned',9081377],['Palindromic ambiguous dropped',8960220],['Canonical table',8960220]]}],'One canonical table per study and a QC report of every drop.');
D('gwas-catalog-region-fetch','Pull GWAS stats around APOE.','GCST + chr19 window',['Tabix query on the FTP','Harmonise columns','Save the slice'],
 ['manhattan',{peaks:[19],zoom:true}],'A harmonised summary-statistics slice for the window.');
D('eqtl-catalogue-region-fetch','Pull eQTL stats for SORT1 in liver.','dataset + region',['Tabix query on the eQTL Catalogue','Keep the window','Harmonise columns'],
 ['manhattan',{peaks:[1],zoom:true}],'A cis-eQTL slice ready for colocalisation.');
D('ukb-ppp-region-fetch','Pull plasma protein QTLs for PCSK9.','protein + ancestry + region',['Find the UKB-PPP file','Slice the window','Harmonise columns'],
 ['manhattan',{peaks:[1],zoom:true}],'A pQTL slice ready for LocusCompare.');
D('ld-1000g-region-compute','Which neighbours are in LD with my lead SNP?','lead variant + window',['Load 1000 Genomes, chosen ancestry','Compute r² with every neighbour','Write the table'],
 ['ld',{}],'An r² table coloured the way locus plots colour LD.');
D('locuscompare-region-render','Do the GWAS and eQTL signals share a cause?','two summary-stat slices',['Align both studies','Colour by LD with the lead','Draw the 4-panel plot'],
 ['locus',{}],'A 4-panel LocusCompare plot: points on the diagonal suggest one shared variant.');
D('snp-phewas','What else is rs7903146 associated with?','rsID: rs7903146',['Read Pan-UKB, FinnGen and MVP','Keep nulls as well as hits','Judge replication'],
 ['forest',{items:[['Type 2 diabetes',1.38,1.34,1.42],['HbA1c',1.12,1.09,1.15],['BMI',0.98,0.96,1.0],['Gallstones',1.06,1.0,1.12]]}],'A PheWAS table and a replication matrix across three biobanks.');
D('ukb-navigator','Which UK Biobank fields cover sleep?','question: sleep',['Embed the question','Search 12,000+ fields','Link related papers'],
 ['table',{cols:['Field','Name','Participants'],rows:[['1160','Sleep duration','501,000'],['1200','Sleeplessness / insomnia','502,000'],['1220','Daytime dozing','499,000'],['90004','Accelerometer sleep','103,000']]}],'Matching fields and papers for your question.');

/* ---------- populations ---------- */
D('claw-ancestry-pca','Where does my cohort sit among world populations?','cohort.vcf + pop_map',['Merge with 345 SGDP genomes','Run joint PCA','Draw the 4-panel figure'],
 ['pca',{groups:['Africa','Europe','East Asia','South Asia','Americas'],hl:'Cohort'}],'A PCA figure and a table of PCs per sample.');
D('archaic-introgression','Find Neanderthal segments in these genomes.','modern.vcf + archaic.vcf',['Scan with IBDmix','Call segments','Sum per-person burden'],
 ['tracks',{len:100,feats:[[8,15,'n'],[30,34,'n'],[51,60,'d'],[77,83,'n']],labels:['Neanderthal','Denisovan']}],'Introgressed segments and archaic ancestry burden per person.');
D('equity-scorer','How diverse is this dataset?','cohort.vcf',['Heterozygosity and FST','PCA','Composite HEIM score'],
 ['gauge',{v:41,label:'HEIM 41',items:[['Representation',8],['Heterozygosity',12],['Differentiation',11],['Coverage',10]]}],'A 0 to 100 HEIM equity score with its four parts shown.');
D('phylogenetics-builder','Build a tree from these sequences.','sequences.fasta',['Align with MAFFT','Trim and pick a model','Infer with IQ-TREE2'],
 ['tree',{leaves:['SARS-CoV-2','RaTG13','Pangolin CoV','SARS-CoV','Bat SL-CoV','MERS-CoV']}],'A maximum-likelihood tree with support values and a figure.');
D('fastreer','Make a tree straight from this VCF.','samples.vcf',['Cosine distance between samples','Write a PHYLIP matrix','Cluster samples into a tree'],
 ['tree',{leaves:['S1','S2','S3','S4','S5','S6','S7']}],'A Newick tree and a distance matrix.');
D('dnasp','Is this gene under selection?','aligned.fasta',['Diversity and Tajima\'s D','Linkage disequilibrium','McDonald-Kreitman test'],
 ['table',{cols:['Statistic','Value'],rows:[['Nucleotide diversity (π)','0.0041'],['Tajima\'s D','-2.13'],['Fu and Li\'s D*','-2.51'],['MK neutrality index','0.42']],hl:[1]}],'DnaSP 6 statistics, checked against DnaSP\'s own output.');
D('genome-match','Score every pairing in this generation.','genomebook_gen3/',['Load all genomes','Score compatibility for each pair','Rank the pairs'],
 ['rank',{items:['Ada × Ben','Cleo × Dev','Eve × Finn','Gia × Hal'],hl:0}],'Ranked pairings in a synthetic-genetics sandbox.');
D('recombinator','Simulate a child from these two genomes.','parent_a.json + parent_b.json',['Recombine each chromosome','Add new mutations','Check disease loci'],
 ['tracks',{len:100,feats:[[0,38,'a'],[38,70,'b'],[70,100,'a']],labels:['From parent A','From parent B']}],'An offspring genome in a teaching sandbox.');
D('claw-semantic-sim','How isolated is research on each disease?','disease list',['Embed abstracts with PubMedBERT','Measure distances between diseases','Score isolation'],
 ['network',{centre:'Disease',nodes:['Malaria','TB','Leishmaniasis','Diabetes','Asthma','Dengue']}],'Isolation scores per disease (not yet implemented).');

/* ---------- expression ---------- */
D('rnaseq-de','What changes between treated and control?','counts.tsv + metadata.csv',['QC and PCA','Fit your design formula','Contrast treated vs control'],
 ['volcano',{up:'IL6',down:'SOX2'}],'A DE table with volcano, MA and PCA plots.');
D('de-summary','Explain these DE results in plain words.','de_results.tsv',['Rank up and down genes','Group into themes','Write the summary'],
 ['doc',{title:'What changed',secs:['Top up: interferon response','Top down: cell cycle','Themes and caveats']}],'Ranked gene lists and themes, written up.');
D('diff-visualizer','Make the figures for my DE results.','rnaseq-de output/',['Volcano','Heatmap of top genes','HTML report'],
 ['heatmap',{rows:['IL6','CXCL8','TNF','SOX2','MKI67','CCND1'],cols:8}],'Volcano plots, heatmaps and a report from existing results.');
D('pathway-enricher','Which pathways are these genes in?','gene_list.txt',['Query Enrichr','KEGG, GO, Reactome, WikiPathways','Rank by adjusted p'],
 ['bubble',{items:[['Interferon signalling',9],['Cytokine-cytokine receptor',7],['JAK-STAT',6],['Antigen presentation',5],['NF-kB signalling',4]]}],'Ranked pathways and a bubble chart.');
D('scrna-orchestrator','Cluster and label the cells in this sample.','pbmc.h5ad',['QC and doublets','Cluster with Leiden','Find markers, label with CellTypist'],
 ['umap',{clusters:['CD4 T','CD8 T','B cells','NK','Monocytes','Platelets']}],'Clusters, markers and figures.');
D('scrna-embedding','Integrate these batches.','batches.h5ad',['Train scVI','Learn a batch-aware latent space','Save X_scvi'],
 ['umap',{clusters:['Batch 1','Batch 2','Batch 3'],mix:true}],'An integrated h5ad where batches mix and cell types separate.');
D('scrna-embedding-audit','Is this embedding better than PCA?','integrated.h5ad',['Score biology conservation','Score batch removal','Compare with a PCA baseline'],
 ['table',{cols:['Metric','PCA','scVI','Beats PCA'],rows:[['ARI','0.61','0.74','Yes'],['Silhouette (label)','0.52','0.58','Yes'],['kBET','0.31','0.69','Yes'],['Graph connectivity','0.88','0.86','No']],hl:[3]}],'Per-metric verdicts against a PCA baseline.');
D('celltype-specificity-profiler','Which cells express ACE2?','atlas.h5ad + ACE2',['Average expression per cell type','Tau specificity index','Bimodality'],
 ['bars',{items:[['Enterocytes',88],['Kidney proximal tubule',71],['Type II pneumocytes',22],['Endothelial',6],['T cells',1]],unit:'',hl:0}],'A specificity profile: tau 0.91, highly cell-type specific.');
D('marker-dominance-mapper','Map tumour, immune and stroma regions.','spot_markers.csv',['Read 4 marker counts per spot','Pick the dominant marker','Draw the region map'],
 ['tissue',{labels:['Tumour','Immune','Stroma','Proliferative']}],'A region map SVG coloured by the dominant marker.');
D('spatial-transcriptomics','Analyse this Visium slide.','spaceranger_outs/',['QC spots','Cluster with Leiden','Moran\'s I and neighbourhoods'],
 ['tissue',{labels:['Cortex','Medulla','Capsule','Vessel']}],'Spatial clusters, markers and spatially variable genes.');
D('deepspot-m','Predict gene expression from this H&E tile.','he_tile_224px.png',['Score the tile with DeepSpot-M','Predict log1p-CPM per gene','Write the CSV'],
 ['he',{genes:['EPCAM','CD3E','COL1A1','MKI67']}],'Per-gene expression predicted from histology alone.');
D('cell-detection','Count and measure the cells in this image.','well_A1.tif',['Segment with Cellpose','Measure area and shape','Export masks and CSV'],
 ['cells',{}],'Masks plus per-cell size and shape.');
D('xena-tcga-gene-query','Is TP53 linked to survival in breast cancer?','gene + cancer type',['Tumour vs normal','Correlations','Survival split by expression'],
 ['curve',{kind:'km',series:['High expression','Low expression']}],'Tumour-normal, correlation and survival statistics.');

/* ---------- proteins and clocks ---------- */
D('affinity-proteomics','Which proteins differ between cases and controls?','olink_npx.csv',['Platform-aware QC','Normalise','Differential abundance'],
 ['volcano',{up:'IL6',down:'LEP'}],'A DA table with volcano, heatmap and PCA.');
D('proteomics-de','Which proteins change in my LFQ data?','proteinGroups.txt',['Filter and log-transform','Impute missing values','t-test with s0-based FDR'],
 ['volcano',{up:'HSPA5',down:'ALB'}],'DE results and plots from MaxQuant or DIA-NN output.');
D('proteomics-clock','How old are my organs, by protein?','olink_npx.csv',['Match clock proteins','Apply organ clocks','Report coverage'],
 ['organs',{age:54,items:[['Heart',58],['Kidney',63],['Liver',51],['Brain',55],['Immune',49]]}],'Organ ages next to calendar age, with protein coverage.');
D('organ-aging-studio','Why is my kidney age high?','olink_npx.csv',['Apply the kidney clock','Break into per-protein contributions','Rank the drivers'],
 ['bars',{items:[['CST3',3.1],['LTBP2',2.2],['REN',1.4],['SLC34A1',0.9],['UMOD',-0.8]],unit:'years',hl:0}],'Per-protein contributions that explain each organ age.');
D('methylation-clock','What is the epigenetic age of these samples?','GSE40279',['Load methylation beta values','Apply PyAging clocks','Diagnostics'],
 ['scatter',{xl:'Calendar age',yl:'Epigenetic age'}],'Predicted ages per sample with diagnostics.');
D('struct-predictor','Predict the structure of this protein.','protein.yaml',['Run Boltz-2','Score pLDDT per residue','Score PAE'],
 ['structure',{}],'A structure file with confidence coloured per residue.');

/* ---------- DNA sequence models ---------- */
D('analyze-fasta','Give me the basics on this sequence.','gene.fasta',['GC content and ORFs','Molecular weight and pI','Hydrophobicity'],
 ['seq',{seq:'ATGGCGGCTCTGAGCGGCCTGCTGCAGAGCGCCGTGAGCAAGTAA',marks:[[0,3,'start'],[42,45,'stop']]}],'A metrics report: GC 64%, one ORF, MW and pI.');
D('gi-promoter','Where are the promoters in this sequence?','region.fasta',['Upload to the hosted model','Score promoter probability','Call regions'],
 ['signal',{label:'Promoter probability',peaks:[.22,.71]}],'Called promoter regions along the sequence.');
D('gi-splice','Where are the splice sites?','gene.fasta',['Upload to the hosted model','Score donor and acceptor sites','Call sites'],
 ['tracks',{len:100,feats:[[10,22,'e'],[40,50,'e'],[70,86,'e']],splice:true,labels:['Exon','Splice site']}],'Called donor and acceptor sites.');
D('gi-annotation','Predict the gene structure.','contig.fasta',['Upload to the hosted model','Predict exons and strand','Build transcripts'],
 ['tracks',{len:100,feats:[[8,16,'e'],[30,38,'e'],[52,58,'e'],[74,90,'e']],labels:['Predicted exon']}],'Predicted transcripts with exons and strand.');
D('gi-chromatin','What chromatin marks does this sequence carry?','enhancer.fasta',['Upload to the hosted model','Predict 919 tracks','Rank the strongest'],
 ['heatmap',{rows:['H3K27ac','H3K4me1','DNase','CTCF','POLR2A','H3K27me3'],cols:10}],'Track predictions for histone marks, DNase and TF binding.');
D('gi-enhancer','Is this an active enhancer?','windows.fasta',['Score each window with DeepSTARR','Developmental and housekeeping','Rank windows'],
 ['signal',{label:'Enhancer activity',peaks:[.45]}],'Enhancer activity per window.');
D('gi-expression','How much is this gene expressed in liver?','tss_region.fasta + "liver"',['Read the sequence around the TSS','Predict expression for the cell type','Return TPM'],
 ['bars',{items:[['Liver',142],['Kidney',38],['Brain',6],['Heart',12]],unit:'TPM',hl:0}],'Predicted TPM for the described cell type.');

/* ---------- reads, pipelines, QC ---------- */
D('nfcore-sarek-wrapper','Call variants from these exome reads.','samplesheet.csv',['Preflight checks','Map, mark duplicates, recalibrate','Call and annotate'],
 ['flow',{nodes:['FASTQ','BWA-MEM','Markdup','BQSR','HaplotypeCaller','VEP']}],'CRAMs and annotated VCFs ready for clinical skills.');
D('nfcore-rnaseq-wrapper','Process this RNA-seq run.','samplesheet.csv',['Strict preflight','Run nf-core/rnaseq','Collect counts and MultiQC'],
 ['flow',{nodes:['FASTQ','Trim','STAR','Salmon','Counts','MultiQC']}],'A counts matrix, MultiQC and provenance.');
D('nfcore-scrnaseq-wrapper','Process this 10x run.','samplesheet.csv',['Preflight','Run nf-core/scrnaseq','Pick the best h5ad'],
 ['flow',{nodes:['FASTQ','STARsolo','Cell calling','QC','h5ad']}],'An h5ad ready for single-cell analysis.');
D('nfcore-rnastructurome-wrapper','Probe this RNA\'s structure.','samplesheet.csv',['Guide the nf-core run','Reactivities per base','Fold structures'],
 ['seq',{seq:'GGACUUCGGUCCAGGAUCCUGAAAGGAUC',marks:[[3,8,'loop'],[17,22,'loop']]}],'Per-base reactivities and structures (instructions only today).');
D('seq-wrangler','Align these reads.','reads.fastq.gz',['FastQC','Trim','Align with BWA, mark duplicates'],
 ['flow',{nodes:['FASTQ','FastQC','Trim','BWA','Markdup','BAM']}],'BAMs, QC and alignment stats.');
D('seqtk-downsample','Shrink this FASTQ to 1 million reads.','big_R1/R2.fastq.gz',['seqtk sample, seed 12345','Keep pairs together','Gzip out'],
 ['funnel',{steps:[['Reads in',48211904],['Reads out (seeded)',1000000]]}],'A smaller, reproducible FASTQ pair.');
D('sample-qc-triage','Which samples should I drop?','qc_metrics.csv',['Check sex against the form','Check identity and contamination','Check batch shift'],
 ['qc',{n:16,flags:[[3,'fail','Sex mismatch'],[9,'warn','Contamination 3.1%'],[13,'fail','Duplicate identity']]}],'Per-sample flags with fixed thresholds.');
D('multiqc-reporter','Gather all my QC into one report.','qc_outputs/',['Find outputs from 100+ tools','Run MultiQC','Write a per-sample table'],
 ['qc',{n:12,flags:[[5,'warn','High duplication']]}],'One MultiQC HTML report plus a markdown table.');
D('bioqc-mcp','QC these FASTQ files and chart them.','fastq/',['Run FastQC','Aggregate with MultiQC','Draw 20+ charts'],
 ['qc',{n:10,flags:[[2,'warn','Adapter content'],[7,'fail','Low quality tail']]}],'A QC report and charts.');
D('busco-assessor','How complete is this assembly?','assembly.fasta',['Pick the lineage from your description','Run BUSCO','Summarise completeness'],
 ['stack',{items:[['Complete single',91.2],['Complete duplicated',3.1],['Fragmented',2.4],['Missing',3.3]]}],'Completeness scores: 94.3% complete.');
D('claw-amplicon-qc','Prepare these 16S reads for DADA2.','paired_fastq/',['Drop reads with N','Trim primers','Track losses per sample'],
 ['funnel',{steps:[['Raw pairs',84210],['No N bases',83902],['Primers found and trimmed',79615]]}],'Trimmed reads and a loss table, stopping before judgement calls.');
D('claw-metagenomics','What microbes and resistance genes are in this sample?','stool.fastq.gz',['Kraken2 and Bracken','CARD resistome','HUMAnN pathways'],
 ['donut',{items:[['Bacteroides',34],['Faecalibacterium',18],['Prevotella',14],['Bifidobacterium',9],['Other',25]],centre:'3 AMR genes'}],'Taxonomy, resistome and diversity report.');
D('polars-bio','Which variants fall in these regions?','variants.vcf + regions.bed',['Read both files','Overlap intervals','Count per region'],
 ['tracks',{len:100,feats:[[10,30,'r'],[45,60,'r'],[75,90,'r']],dots:true,labels:['Region','Variant']}],'Overlap tables and a report, fast.');

/* ---------- fetchers ---------- */
D('geo-fetch','Get the data for GSE185657.','GSE185657',['Read series metadata','List sample files','Write an nf-core samplesheet'],
 ['files',{items:[['metadata.tsv','12 KB'],['GSM5620001_counts.txt.gz','4.1 MB'],['GSM5620002_counts.txt.gz','4.0 MB'],['samplesheet.csv','2 KB']]}],'metadata.tsv and a ready samplesheet.');
D('ena-fetch','Get the reads for PRJEB12345.','PRJEB12345',['Query the ENA Portal API','List FASTQ links','Write an nf-core samplesheet'],
 ['files',{items:[['metadata.tsv','8 KB'],['ERR1234567_1.fastq.gz','1.2 GB'],['ERR1234567_2.fastq.gz','1.2 GB'],['samplesheet.csv','1 KB']]}],'Run metadata, FASTQ links and a samplesheet.');
D('arrayexpress-fetch','Get E-MTAB-5214.','E-MTAB-5214',['Read the SDRF design','List data files','Write a samplesheet'],
 ['files',{items:[['metadata.tsv','20 KB'],['E-MTAB-5214.sdrf.txt','35 KB'],['samplesheet.csv','3 KB']]}],'Study design and a samplesheet.');
D('biostudies-fetch','Get study S-BSST123.','S-BSST123',['Read study metadata','List attached files','Download'],
 ['files',{items:[['metadata.tsv','6 KB'],['supplementary_table1.xlsx','220 KB'],['images.zip','48 MB']]}],'Metadata and the attached files.');
D('pride-fetch','Get proteomics project PXD012345.','PXD012345',['Query PRIDE Archive','List raw and result files','Write a quantms SDRF'],
 ['files',{items:[['metadata.tsv','9 KB'],['sample01.raw','1.8 GB'],['sdrf.tsv','4 KB']]}],'Project metadata and a quantms-ready SDRF.');
D('article-data-fetcher','Get the data behind this paper.','DOI: 10.1038/s41586-...',['Read the data availability section','Find deposited accessions','Download and write a manifest'],
 ['files',{items:[['GSE accession found','GEO'],['PRJNA accession found','SRA'],['supp_data.csv','1.1 MB'],['manifest.json','3 KB']]}],'Downloaded files with a manifest.');
D('ncbi-datasets','Download the human BRCA1 gene and the SARS-CoV-2 genome.','gene + taxon',['datasets download','Unzip','dataformat to tables'],
 ['files',{items:[['BRCA1 gene.fna','82 KB'],['BRCA1 annotation.gff3','15 KB'],['SARS-CoV-2.fna','30 KB']]}],'FASTA, GFF and reports (instructions only today).');
D('bigquery-public','How many ClinVar variants are pathogenic, by gene?','SQL query',['Estimate cost first','Run read-only SQL','Save results and query'],
 ['bars',{items:[['BRCA2',3412],['BRCA1',2861],['ATM',1520],['MSH2',1214],['TTN',1102]],unit:'variants',hl:0}],'A CSV of results and a report, with cost limits.');

/* ---------- literature ---------- */
D('pubmed-summariser','Brief me on recent papers about GLP-1 and Alzheimer\'s.','search term',['Search PubMed','Keep full abstracts','Write a cited briefing'],
 ['doc',{title:'Briefing: GLP-1 and Alzheimer\'s',secs:['12 papers, 2024 to 2026','Trial results so far','Mechanisms proposed','Every line cited']}],'A briefing where each claim links to its paper.');
D('lit-synthesizer','Synthesise the literature on long-read sequencing in rare disease.','search query',['Search PubMed and bioRxiv','Group into themes','Build the citation graph'],
 ['network',{centre:'Review',nodes:['Diagnostic yield','Repeat expansions','Structural variants','Methylation','Cost']}],'A structured report and a citation graph.');
D('bgpt-mcp','Find studies with methods and effect sizes on vitamin D and fractures.','search query',['Query the BGPT server','Pull methods and results fields','Score quality'],
 ['table',{cols:['Study','Design','Quality'],rows:[['Smith 2023','RCT','High'],['Lee 2022','Cohort','Medium'],['Patel 2021','Meta-analysis','High']]}],'Structured records per paper: methods, results, sample size and quality.');
D('data-extractor','Pull the numbers out of this figure.','figure_3b.png',['Detect the plot type','Calibrate the axes','Read each point'],
 ['extract',{}],'A data table recovered from the image.');
D('protocols-io','Find a protocol for RNA extraction from blood.','keyword',['Search protocols.io','Open the best match','Return the steps'],
 ['steps',{items:['Collect blood in PAXgene tube','Incubate 2 h at room temperature','Centrifuge and wash pellet','Proteinase K digestion','Column purification','DNase treatment and elution']}],'The protocol\'s steps, ready to follow.');
D('labstep','What experiments did we run last week?','Labstep query',['Connect to the notebook','Read experiments and protocols','List inventory used'],
 ['table',{cols:['Experiment','Protocol','Date'],rows:[['qPCR run 14','qPCR SYBR','14 Dec'],['Western blot 7','WB standard','16 Dec'],['RNA extraction','PAXgene','18 Dec']]}],'Notebook records in one list.');
D('turingdb-graph','Which drugs target genes linked to asthma?','graph query',['Build the knowledge graph','Query disease to gene to drug','Version the result'],
 ['network',{centre:'Asthma',nodes:['IL5','IL4R','TSLP','Mepolizumab','Dupilumab','Tezepelumab']}],'A queried graph and a report.');

/* ---------- platform ---------- */
D('bio-orchestrator','Here is a VCF. What can you do with it?','sample.vcf',['Detect the file type','Pick the right skills','Plan the chain'],
 ['flow',{nodes:['VCF','variant-annotation','clinical-variant-reporter','pharmgx-reporter','Report']}],'A plan and one combined report.');
D('bioconductor-bridge','Which Bioconductor packages should I use for ATAC-seq?','task description',['Search Bioconductor','Recommend packages','Write starter R code'],
 ['code',{lines:['library(ATACseqQC)','library(ChIPseeker)','library(DiffBind)','peaks <- readPeakFile("peaks.bed")','plotAnnoPie(annotatePeak(peaks))']}],'Package picks and starter R scripts.');
D('galaxy-bridge','Find a Galaxy tool to trim adapters.','task description',['Search 8,000+ tools','Score by multiple signals','Run on usegalaxy.org'],
 ['rank',{items:['Trimmomatic','Cutadapt','fastp','Trim Galore!'],hl:1}],'Tool picks and job results.');
D('flow-bio','Launch the RNA-seq pipeline on Flow.bio.','FASTQ + credentials',['Sign in','Upload samples','Launch and check status'],
 ['flow',{nodes:['Upload','Pipeline','Running','Done']}],'Pipeline runs on Flow.bio.');
D('illumina-bridge','Import this DRAGEN run.','dragen_export/',['Parse the sample sheet','Pick the right VCFs','Normalise QC metrics'],
 ['files',{items:[['SampleSheet.csv','parsed'],['sample1.hard-filtered.vcf.gz','selected'],['sample1.mapping_metrics.csv','normalised'],['manifest.json','written']]}],'A sample manifest ready for local follow-up.');
D('skill-builder','Make me a new skill from this spec.','new_skill.yaml',['Scaffold SKILL.md','Write the script stub and tests','Register in the CLI'],
 ['code',{lines:['skills/my-skill/','  SKILL.md','  my_skill.py','  tests/test_my_skill.py','  demo/','catalog.json  (updated)']}],'A conforming skill folder with tests.');
D('clawpathy-autoresearch','Improve this skill\'s instructions.','task + rubric',['Rewrite SKILL.md','Run it on the task','Score with a judge, keep or revert'],
 ['curve',{kind:'learn'}],'An improved SKILL.md, kept only when the judge score rises.');
D('repro-enforcer','Package this analysis so others can rerun it.','finished analysis',['Write a Conda environment','Write a Singularity definition','Write a Nextflow pipeline'],
 ['code',{lines:['bundle/','  environment.yml','  container.def','  main.nf','  checksums.sha256']}],'A reproducible bundle (instructions only today).');

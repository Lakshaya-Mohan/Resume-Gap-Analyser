import 'dart:convert';
import 'dart:io' as io;
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:url_launcher/url_launcher.dart';
import 'package:syncfusion_flutter_pdf/pdf.dart';
import 'package:archive/archive.dart';

void main() {
  runApp(const ResumeMatcherApp());
}

class ResumeMatcherApp extends StatelessWidget {
  const ResumeMatcherApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Resume Matcher',
      theme: ThemeData(
        primarySwatch: Colors.indigo,
        useMaterial3: true,
      ),
      home: const LandingPage(),
    );
  }
}

enum AnalysisMode { bulk, gap, interview }

class LandingPage extends StatelessWidget {
  const LandingPage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [Colors.indigo.shade900, Colors.indigo.shade600],
          ),
        ),
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(30),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(Icons.rocket_launch, size: 80, color: Colors.white),
                const SizedBox(height: 20),
                const Text(
                  'SkillBuddy',
                  style: TextStyle(fontSize: 32, fontWeight: FontWeight.bold, color: Colors.white),
                ),
                const SizedBox(height: 10),
                Text(
                  'An AI-Based Resume Intelligence System',
                  style: TextStyle(fontSize: 16, color: Colors.white.withValues(alpha: 0.8)),
                ),
                const SizedBox(height: 50),
                _buildModeCard(
                  context,
                  title: 'Bulk Resume Analyser',
                  description: 'Match multiple resumes to find the best fits and strengths.',
                  icon: Icons.groups,
                  mode: AnalysisMode.bulk,
                ),
                const SizedBox(height: 15),
                _buildModeCard(
                  context,
                  title: 'Skill Gap Analyser',
                  description: 'Deep dive into 1 resume to identify missing skills perfectly.',
                  icon: Icons.analytics,
                  mode: AnalysisMode.gap,
                ),
                const SizedBox(height: 15),
                _buildModeCard(
                  context,
                  title: 'Interview Preparation',
                  description: 'Specialized report to prepare for interviews based on your resume.',
                  icon: Icons.question_answer,
                  mode: AnalysisMode.interview,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildModeCard(BuildContext context, {required String title, required String description, required IconData icon, required AnalysisMode mode}) {
    return InkWell(
      onTap: () => Navigator.push(
        context,
        MaterialPageRoute(builder: (context) => ResumeMatcherScreen(mode: mode)),
      ),
      child: Card(
        elevation: 8,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(15)),
        child: Padding(
          padding: const EdgeInsets.all(20.0),
          child: Row(
            children: [
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.indigo.shade50,
                  shape: BoxShape.circle,
                ),
                child: Icon(icon, color: Colors.indigo.shade700, size: 30),
              ),
              const SizedBox(width: 20),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 4),
                    Text(description, style: TextStyle(color: Colors.grey.shade600, fontSize: 13)),
                  ],
                ),
              ),
              Icon(Icons.arrow_forward_ios, color: Colors.grey.shade400, size: 16),
            ],
          ),
        ),
      ),
    );
  }
}

class ResumeMatcherScreen extends StatefulWidget {
  final AnalysisMode mode;
  const ResumeMatcherScreen({super.key, required this.mode});

  @override
  State<ResumeMatcherScreen> createState() => _ResumeMatcherScreenState();
}

class _ResumeMatcherScreenState extends State<ResumeMatcherScreen> {
  final TextEditingController _jobDescController = TextEditingController();
  List<PlatformFile> _selectedFiles = [];
  PlatformFile? _selectedJdFile;
  bool _isLoading = false;

  // PICK JD FILE
  Future<void> _pickJdFile() async {
    final result = await FilePicker.platform.pickFiles(
      allowMultiple: false,
      withData: true,
      type: FileType.custom,
      allowedExtensions: ['pdf', 'txt'],
    );

    if (result != null) {
      final file = result.files.first;
      String content = await _readResumeContent(file);
      setState(() {
        _selectedJdFile = file;
        _jobDescController.text = content;
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('JD loaded from ${file.name}')),
        );
      }
    }
  }

  // PICK RESUMES
  Future<void> _pickResumes() async {
    final result = await FilePicker.platform.pickFiles(
      allowMultiple: widget.mode == AnalysisMode.bulk,
      withData: true, // Crucial for Web to get bytes
      type: FileType.custom,
      allowedExtensions: ['pdf', 'docx', 'txt'],
    );

    if (result != null) {
      setState(() {
        if (widget.mode != AnalysisMode.bulk) {
          _selectedFiles = [result.files.first];
        } else {
          _selectedFiles = result.files;
        }
      });
    }
  }

  // READ FILE CONTENT (Web Safe)
  Future<String> _readResumeContent(PlatformFile file) async {
    try {
      final List<int> bytes;
      if (kIsWeb) {
        if (file.bytes == null) return '';
        bytes = file.bytes!;
      } else {
        // Mobile/Desktop: use path if bytes are null
        if (file.bytes != null) {
          bytes = file.bytes!;
        } else if (file.path != null) {
          bytes = await io.File(file.path!).readAsBytes();
        } else {
          return '';
        }
      }

      final String extension = (file.extension ?? '').toLowerCase();

      String textContent = '';
      if (extension == 'txt') {
        textContent = utf8.decode(bytes);
      } else if (extension == 'pdf') {
        final PdfDocument document = PdfDocument(inputBytes: bytes);
        textContent = PdfTextExtractor(document).extractText();
        document.dispose();
      } else if (extension == 'docx') {
        final archive = ZipDecoder().decodeBytes(bytes);
        for (final zipFile in archive) {
          if (zipFile.name == 'word/document.xml') {
            final xmlContent = utf8.decode(zipFile.content as List<int>);
            textContent = xmlContent.replaceAll(RegExp(r'<[^>]*>'), ' ');
            break;
          }
        }
      }
      
      // BASIC CLEANING (To help local analysis)
      // Normalize spaces and remove excessive newlines
      textContent = textContent.replaceAll(RegExp(r'\s+'), ' ');
      // Try to repair obviously broken words (e.g., "- ")
      textContent = textContent.replaceAll(RegExp(r'(\w+)-\s+'), r'\1');
      return textContent.trim();
    } catch (e) {
      debugPrint('Error reading file ${file.name}: $e');
    }
    return '';
  }

  // Helper to read local file bytes (Only called on non-Web)
  // Removed explicit File usage here to keep it in line with imports

  // CALL BACKEND API
  Future<void> _matchResumes() async {
    final bool isInterview = widget.mode == AnalysisMode.interview;
    if ((_jobDescController.text.isEmpty && !isInterview) || _selectedFiles.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please enter job description or upload resumes')),
      );
      return;
    }

    setState(() => _isLoading = true);

    try {
      List<String> resumeTexts = [];
      for (var file in _selectedFiles) {
        String content = await _readResumeContent(file);
        resumeTexts.add(content);
      }

      String url = 'http://127.0.0.1:5000/match';
      // Use kIsWeb and defaultTargetPlatform instead of Platform
      if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
        url = 'http://10.107.241.107:5000/match';
      }

      final response = await http.post(
        Uri.parse(url),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'job_description': _jobDescController.text,
          'resumes': resumeTexts,
          'generate_questions': widget.mode == AnalysisMode.interview, // Fast Mode for Bulk/Gap
        }),
      ).timeout(const Duration(seconds: 180));

      if (response.statusCode == 200) {
        final Map<String, dynamic> data;
        try {
          data = jsonDecode(response.body);
        } catch (e) {
          throw Exception('Backend returned invalid JSON response');
        }

        final List results = data['results'] ?? [];
        final Map<String, dynamic>? engines = data['engines'];
        
        if (!mounted) return;
        
        if (results.isEmpty) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('No results found. Please check JD or resumes.')),
          );
          return;
        }

        if (widget.mode != AnalysisMode.bulk) {
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (context) => DetailsScreen(
                result: results[0],
                engines: engines,
                file: _selectedFiles[0],
                mode: widget.mode,
              ),
            ),
          );
        } else {
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (context) => ResultsScreen(
                results: results,
                engines: engines,
                files: _selectedFiles,
                jobDescription: _jobDescController.text,
              ),
            ),
          );
        }
      } else {
        String errorMsg;
        try {
          final Map<String, dynamic> errorData = jsonDecode(response.body);
          errorMsg = errorData['error'] ?? 'Server error ${response.statusCode}';
        } catch (_) {
          errorMsg = 'Server error ${response.statusCode}';
        }
        throw Exception(errorMsg);
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed: $e')),
        );
      }
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.grey[50],
      appBar: AppBar(
        title: Text(
          widget.mode == AnalysisMode.bulk 
            ? 'Bulk Analysis' 
            : widget.mode == AnalysisMode.gap 
                ? 'Skill Gap Engine' 
                : 'Interview Coach'
        ),
        backgroundColor: Colors.white,
        surfaceTintColor: Colors.white,
        elevation: 0,
        centerTitle: true,
      ),
      body: _isLoading 
        ? Center(child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const CircularProgressIndicator(strokeWidth: 6),
              const SizedBox(height: 24),
              Text(
                widget.mode == AnalysisMode.bulk 
                    ? "Evaluating candidates..." 
                    : widget.mode == AnalysisMode.gap
                        ? "Identifying gaps..."
                        : "Generating coaching prep...", 
                style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 18, color: Colors.indigo)
              ),
            ],
          ))
        : SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 24.0, vertical: 16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _buildModeIllustration(),
                const SizedBox(height: 24),
                
                const Text('Job Description', style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: Colors.indigo, letterSpacing: 0.5)),
                const SizedBox(height: 12),
                Container(
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(16),
                    boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.05), blurRadius: 10, offset: const Offset(0, 4))],
                  ),
                  child: Column(
                    children: [
                      Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 16),
                        child: TextField(
                          controller: _jobDescController,
                          maxLines: 5,
                          decoration: InputDecoration(
                            border: InputBorder.none,
                            hintText: 'Paste Job Description here or upload a file...',
                            hintStyle: TextStyle(color: Colors.grey[400], fontSize: 14),
                          ),
                        ),
                      ),
                      const Divider(height: 1),
                      ListTile(
                        onTap: _pickJdFile,
                        leading: Icon(Icons.description, color: Colors.indigo[300]),
                        title: Text(_selectedJdFile == null ? 'Upload JD PDF/TXT' : _selectedJdFile!.name, 
                          style: TextStyle(fontSize: 13, fontWeight: _selectedJdFile != null ? FontWeight.bold : FontWeight.normal)),
                        trailing: const Icon(Icons.add_circle_outline, size: 20, color: Colors.indigo),
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 32),

                const Text('Upload Resumes', style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: Colors.indigo, letterSpacing: 0.5)),
                const SizedBox(height: 12),
                InkWell(
                  onTap: _pickResumes,
                  borderRadius: BorderRadius.circular(16),
                  child: Container(
                    width: double.infinity,
                    padding: const EdgeInsets.symmetric(vertical: 32),
                    decoration: BoxDecoration(
                      color: Colors.indigo[50],
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: Colors.indigo.withOpacity(0.2)),
                    ),
                    child: Column(
                      children: [
                        Icon(Icons.cloud_upload_outlined, size: 48, color: Colors.indigo[700]),
                        const SizedBox(height: 12),
                        Text('Tap to select ${widget.mode == AnalysisMode.bulk ? 'resumes' : 'resume'}', 
                          style: TextStyle(color: Colors.indigo[700], fontWeight: FontWeight.bold)),
                        const SizedBox(height: 4),
                        Text('PDF, DOCX, or TXT (Max 5MB)', style: TextStyle(color: Colors.indigo[300], fontSize: 12)),
                      ],
                    ),
                  ),
                ),
                
                if (_selectedFiles.isNotEmpty) ...[
                  const SizedBox(height: 16),
                  ListView.builder(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    itemCount: _selectedFiles.length,
                    itemBuilder: (context, index) {
                      return Container(
                        margin: const EdgeInsets.only(bottom: 8),
                        decoration: BoxDecoration(
                          color: Colors.white,
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: ListTile(
                          leading: const Icon(Icons.article, color: Colors.red),
                          title: Text(_selectedFiles[index].name, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.bold)),
                          subtitle: Text("${(_selectedFiles[index].size / 1024).toStringAsFixed(1)} KB", style: const TextStyle(fontSize: 11)),
                          trailing: IconButton(
                            icon: const Icon(Icons.delete_outline, color: Colors.grey, size: 20),
                            onPressed: () => setState(() => _selectedFiles.removeAt(index)),
                          ),
                        ),
                      );
                    },
                  ),
                ],

                const SizedBox(height: 40),
                
                SizedBox(
                  width: double.infinity,
                  height: 56,
                  child: ElevatedButton(
                    onPressed: _matchResumes,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.indigo,
                      foregroundColor: Colors.white,
                      elevation: 4,
                      shadowColor: Colors.indigo.withOpacity(0.4),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                    ),
                    child: const Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Text('START ANALYSIS', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, letterSpacing: 1)),
                        SizedBox(width: 12),
                        Icon(Icons.auto_awesome, size: 20),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 20),
              ],
            ),
          ),
    );
  }

  Widget _buildModeIllustration() {
    IconData icon;
    String text;
    switch(widget.mode) {
      case AnalysisMode.bulk:
        icon = Icons.groups_3_outlined;
        text = "Process multiple candidates to find the top match.";
        break;
      case AnalysisMode.gap:
        icon = Icons.troubleshoot;
        text = "Scan your resume against a target JD to find critical gaps.";
        break;
      case AnalysisMode.interview:
        icon = Icons.psychology_outlined;
        text = "Get expert questions tailored to your project history.";
        break;
    }
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.indigo[900],
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        children: [
          Icon(icon, size: 40, color: Colors.white.withOpacity(0.9)),
          const SizedBox(width: 16),
          Expanded(child: Text(text, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w500))),
        ],
      ),
    );
  }
}

// RESULTS SCREEN
class ResultsScreen extends StatelessWidget {
  final List results;
  final Map<String, dynamic>? engines; // NEW: Engines info
  final List<PlatformFile> files;
  final String jobDescription;

  const ResultsScreen({super.key, required this.results, this.engines, required this.files, required this.jobDescription});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Ranking Results')),
      body: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: results.length,
        itemBuilder: (context, index) {
          final res = results[index];
          final file = files[res['resume_index']];
          final double score = res['score'].toDouble();
          final bool isJdLess = res['is_jd_less'] ?? false;

          return Card(
            margin: const EdgeInsets.only(bottom: 12),
            child: ListTile(
              contentPadding: const EdgeInsets.all(16),
              title: Text(file.name, style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Expanded(
                        child: LinearProgressIndicator(
                          value: score / 100,
                          backgroundColor: Colors.grey[200],
                          color: score > 70 ? Colors.green : (score > 40 ? Colors.orange : Colors.red),
                        ),
                      ),
                      const SizedBox(width: 10),
                      Text(isJdLess ? "Profile Mode" : "${score.toStringAsFixed(1)}%", style: const TextStyle(fontWeight: FontWeight.bold)),
                    ],
                  ),
                ],
              ),
              trailing: const Icon(Icons.chevron_right),
              onTap: () {
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (context) => DetailsScreen(
                    result: res, 
                    engines: engines, // Pass engines down
                    file: file,
                    mode: AnalysisMode.bulk,
                  )),
                );
              },
            ),
          );
        },
      ),
    );
  }
}

// DETAILS SCREEN
class DetailsScreen extends StatefulWidget {
  final Map<String, dynamic> result;
  final Map<String, dynamic>? engines; // NEW: Engines info
  final PlatformFile file;
  final AnalysisMode mode;

  const DetailsScreen({super.key, required this.result, this.engines, required this.file, required this.mode});

  @override
  State<DetailsScreen> createState() => _DetailsScreenState();
}

class _DetailsScreenState extends State<DetailsScreen> {
  late Map<String, dynamic> currentResult;
  bool _isGeneratingMore = false;

  @override
  void initState() {
    super.initState();
    currentResult = Map<String, dynamic>.from(widget.result);
  }

  Future<void> _generateMoreQuestions() async {
    setState(() => _isGeneratingMore = true);
    try {
      // Simulate fetching more specialized questions
      await Future.delayed(const Duration(milliseconds: 1500));
      
      setState(() {
        final prep = currentResult['interview_prep'] as Map<String, dynamic>;
        final List projects = prep['projects'] as List;
        final List technical = prep['technical'] as List;
        
        // Add more coaching-style project questions
        projects.add("How did you handle specific technical debt in your most complex project? What were the long-term trade-offs?");
        projects.add("If you had to scale the project mentioned in your resume to 10x more users, what is the FIRST architectural change you'd make?");
        
        // Add more coaching-style questions as Strings (consistent with AI output)
        technical.add("Regarding the technical stack in your resume, what's a common anti-pattern you've seen and how do you avoid it?");
        technical.add("Looking at your matched skills, can you describe a time you had to learn a new framework under a tight project deadline?");
        
        _isGeneratingMore = false;
      });
      
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Diverse coaching questions added!')),
        );
      }
    } catch (e) {
      if (mounted) setState(() => _isGeneratingMore = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    // Determine order based on mode
    List<Widget> sections = [];
    sections.add(_buildHeaderPanel());
    if (widget.engines != null) {
      sections.add(const SizedBox(height: 12));
      sections.add(_buildEngineStatusSection());
    }
    sections.add(const SizedBox(height: 25));
    sections.add(_buildProfessionalFitSection());
    sections.add(const SizedBox(height: 25));

    if (widget.mode == AnalysisMode.interview) {
      sections.add(_buildInterviewSection());
      sections.add(const SizedBox(height: 25));
      sections.add(_buildEvidenceStrengthsSection());
    } else if (widget.mode == AnalysisMode.gap) {
      sections.add(_buildResumeWritingScoreSection());
      sections.add(const SizedBox(height: 25));
      sections.add(_buildGapsSection("Critical Skill Gaps Identified"));
      sections.add(const SizedBox(height: 25));
      sections.add(_buildRecommendationsSection());
      sections.add(const SizedBox(height: 25));
      sections.add(_buildTipsSection());
      sections.add(const SizedBox(height: 25));
      sections.add(_buildEvidenceStrengthsSection());
    } else {
      // BULK MODE (Employer POV)
      sections.add(_buildResumeWritingScoreSection());
      sections.add(const SizedBox(height: 25));
      sections.add(_buildDetailedSkillsSection()); // NEW: Detailed skills for employer
      sections.add(const SizedBox(height: 25));
      sections.add(_buildEvidenceStrengthsSection());
      sections.add(const SizedBox(height: 25));
      sections.add(_buildGapsSection("JD Compatibility Gaps"));
      // Removed: Recommendations (courses), Tips, Interview
    }

    return Scaffold(
      backgroundColor: Colors.grey[50],
      appBar: AppBar(
        title: Text(widget.mode == AnalysisMode.interview ? "Interview Strategy" : "Analysis Report"),
        backgroundColor: Colors.transparent,
        elevation: 0,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: sections,
        ),
      ),
    );
  }

  Widget _buildHeaderPanel() {
    final score = double.tryParse(currentResult['score'].toString()) ?? 0.0;
    final field = currentResult['predicted_field'] ?? "Software Engineering";
    final level = currentResult['career_level'] ?? "Fresher";
    final bool isJdLess = currentResult['is_jd_less'] ?? false;

    return Container(
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [Colors.indigo.shade800, Colors.indigo.shade500],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(24),
        boxShadow: [
          BoxShadow(color: Colors.indigo.withOpacity(0.3), blurRadius: 15, offset: const Offset(0, 8))
        ],
      ),
      child: Column(
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(4),
                decoration: const BoxDecoration(color: Colors.white, shape: BoxShape.circle),
                child: CircularProgressIndicator(
                  value: isJdLess ? 1.0 : score / 100,
                  backgroundColor: Colors.white,
                  color: isJdLess ? Colors.green.shade300 : Colors.indigo.shade300,
                  strokeWidth: 8,
                  semanticsLabel: 'Match Score',
                ),
              ),
              const SizedBox(width: 20),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(isJdLess ? "Skill Analysis" : "${score.toStringAsFixed(1)}% Match", style: const TextStyle(color: Colors.white, fontSize: 24, fontWeight: FontWeight.bold)),
                    Text(widget.file.name, style: TextStyle(color: Colors.white.withOpacity(0.9), fontSize: 13)),
                  ],
                ),
              ),
              const Icon(Icons.verified, color: Colors.white, size: 32),
            ],
          ),
          const SizedBox(height: 20),
          Row(
            children: [
              _buildHeaderBadge(field, Icons.psychology),
              const SizedBox(width: 8),
              _buildHeaderBadge(level, Icons.trending_up),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildHeaderBadge(String text, IconData icon) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.15),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: Colors.white.withOpacity(0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, color: Colors.white, size: 14),
          const SizedBox(width: 6),
          Text(text.toUpperCase(), style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.bold, letterSpacing: 0.5)),
        ],
      ),
    );
  }

  Widget _buildResumeWritingScoreSection() {
    final score = int.tryParse(currentResult['resume_writing_score'].toString()) ?? 0;
    final List sections = currentResult['found_sections'] ?? [];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("Resume Writing Quality", style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
        const SizedBox(height: 12),
        Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: Colors.grey.shade200),
          ),
          child: Column(
            children: [
              Row(
                children: [
                  Stack(
                    alignment: Alignment.center,
                    children: [
                      SizedBox(
                        height: 60,
                        width: 60,
                        child: CircularProgressIndicator(
                          value: score / 100,
                          backgroundColor: Colors.grey[100],
                          color: score > 75 ? Colors.green : Colors.orange,
                          strokeWidth: 6,
                        ),
                      ),
                      Text("$score", style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 18)),
                    ],
                  ),
                  const SizedBox(width: 20),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text("Writing Score", style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                        const SizedBox(height: 4),
                        Text(
                          score > 70 ? "Excellent structure and content coverage." : "Some critical sections might be missing or thin.",
                          style: TextStyle(color: Colors.grey[600], fontSize: 13),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              const Divider(height: 30),
              const Align(
                alignment: Alignment.centerLeft,
                child: Text("SECTIONS DETECTED", style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, letterSpacing: 1, color: Colors.grey)),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: sections.map((s) => Chip(
                  label: Text(s.toString(), style: const TextStyle(fontSize: 11)),
                  backgroundColor: Colors.green.shade50,
                  side: BorderSide(color: Colors.green.shade100),
                  padding: EdgeInsets.zero,
                  materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                )).toList(),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildDetailedSkillsSection() {
    final List identifiedSkills = currentResult['identified_skills'] ?? [];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            const Text("Identified Professional Skills", style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.indigo)),
            Icon(Icons.workspace_premium, color: Colors.indigo.shade300),
          ],
        ),
        const SizedBox(height: 12),
        if (identifiedSkills.isEmpty)
          const Text("No specific technical keywords detected.", style: TextStyle(fontStyle: FontStyle.italic, color: Colors.grey))
        else
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: identifiedSkills.map((skillObj) => Chip(
              label: Text(skillObj['skill'].toString(), style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
              backgroundColor: Colors.indigo.shade50,
              side: BorderSide(color: Colors.indigo.shade100),
              avatar: const Icon(Icons.star, size: 14, color: Colors.indigo),
              padding: const EdgeInsets.symmetric(horizontal: 4),
              materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
            )).toList(),
          ),
      ],
    );
  }

  Widget _buildRecommendationsSection() {
    final List courses = currentResult['recommended_courses'] ?? [];
    final List videos = currentResult['recommended_videos'] ?? [];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            const Text("Learning Path", style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.indigo)),
            Icon(Icons.auto_stories, color: Colors.indigo.shade300),
          ],
        ),
        const SizedBox(height: 12),
        
        const Text("CURATED COURSES", style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.grey, letterSpacing: 1)),
        const SizedBox(height: 8),
        SizedBox(
          height: 110,
          child: ListView.builder(
            scrollDirection: Axis.horizontal,
            itemCount: courses.length,
            itemBuilder: (context, index) {
              final course = courses[index];
              return _buildResourceCard(
                course['name'],
                "Recommended Course",
                Icons.school,
                Colors.blue.shade700,
                course['url'],
              );
            },
          ),
        ),
        
        const SizedBox(height: 16),
        const Text("BONUS VIDEOS", style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.grey, letterSpacing: 1)),
        const SizedBox(height: 8),
        SizedBox(
          height: 110,
          child: ListView.builder(
            scrollDirection: Axis.horizontal,
            itemCount: videos.length,
            itemBuilder: (context, index) {
              final video = videos[index];
              return _buildResourceCard(
                video['title'],
                "Exclusive Video",
                Icons.play_circle_fill,
                Colors.red.shade700,
                video['url'],
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildResourceCard(String title, String type, IconData icon, Color color, String url) {
    return GestureDetector(
      onTap: () async {
        final uri = Uri.parse(url);
        if (await canLaunchUrl(uri)) {
          await launchUrl(uri);
        }
      },
      child: Container(
        width: 180,
        margin: const EdgeInsets.only(right: 12),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: Colors.grey.shade200),
          boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.02), blurRadius: 5)],
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Row(
              children: [
                Icon(icon, size: 16, color: color),
                const SizedBox(width: 4),
                Text(type, style: TextStyle(fontSize: 10, color: Colors.grey[600], fontWeight: FontWeight.bold)),
              ],
            ),
            Text(
              title,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
            ),
            Row(
              children: [
                Text("Open", style: TextStyle(fontSize: 10, color: color, fontWeight: FontWeight.bold)),
                Icon(Icons.arrow_right, size: 14, color: color),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildProfessionalFitSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("Professional Fit Narrative", style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.indigo)),
        const SizedBox(height: 12),
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: Colors.grey.shade200),
            boxShadow: [
              BoxShadow(color: Colors.black.withOpacity(0.03), blurRadius: 10, offset: const Offset(0, 4))
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(Icons.auto_awesome, color: Colors.amber[700], size: 20),
                  const SizedBox(width: 8),
                  const Text("AI Synthesis", style: TextStyle(fontWeight: FontWeight.bold, color: Colors.indigo)),
                ],
              ),
              const SizedBox(height: 10),
              Text(
                currentResult['fit_summary'] ?? "Analysis complete. Matching profile found.",
                style: const TextStyle(fontSize: 15, height: 1.5, color: Colors.black87),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildEvidenceStrengthsSection() {
    final List matched = currentResult['matched_points'] ?? [];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("Matched Competencies with Evidence", style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
        const SizedBox(height: 12),
        if (matched.isEmpty)
          const Text("No direct matches found.", style: TextStyle(fontStyle: FontStyle.italic, color: Colors.grey))
        else
          ...matched.map((m) {
            return Card(
              elevation: 0,
              margin: const EdgeInsets.only(bottom: 12),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16), side: BorderSide(color: Colors.grey.shade200)),
              child: ExpansionTile(
                leading: const Icon(Icons.check_circle_rounded, color: Colors.green),
                title: Text(m['point'], style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                subtitle: const Text("Evidence found in resume", style: TextStyle(fontSize: 12, color: Colors.grey)),
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                    child: Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(color: Colors.grey[50], borderRadius: BorderRadius.circular(8)),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Icon(Icons.format_quote, size: 16, color: Colors.indigo),
                          const SizedBox(width: 8),
                          Expanded(child: Text(m['evidence'], style: const TextStyle(fontStyle: FontStyle.italic, color: Colors.black54))),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            );
          }).toList(),
      ],
    );
  }

  Widget _buildGapsSection(String title) {
    final List gaps = currentResult['missing_points'] ?? [];
    final List missingSkillResources = currentResult['missing_skills_courses'] ?? [];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.redAccent)),
        const SizedBox(height: 12),
        if (gaps.isEmpty)
          const Text("Perfect match! No gaps identified.", style: TextStyle(fontStyle: FontStyle.italic))
        else
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: Colors.red.shade50.withOpacity(0.5),
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: Colors.red.shade100),
            ),
            child: Column(
              children: gaps.map((p) => ListTile(
                leading: const Icon(Icons.cancel_outlined, color: Colors.redAccent, size: 20),
                title: Text(p.toString(), style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500)),
                dense: true,
              )).toList(),
            ),
          ),
        
        if (widget.mode != AnalysisMode.bulk && missingSkillResources.isNotEmpty) ...[
          const SizedBox(height: 24),
          const Text("ACTIONABLE LEARNING RESOURCES", style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.grey, letterSpacing: 1)),
          const SizedBox(height: 12),
          ...missingSkillResources.map((item) {
            final skill = item['skill'];
            final course = item['course'];
            final youtube = item['youtube'];
            return _buildSkillResourceTile(skill, course, youtube);
          }),
        ],
      ],
    );
  }

  Widget _buildSkillResourceTile(String skill, Map? course, Map? youtube) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.orange.shade100),
        boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.03), blurRadius: 10, offset: const Offset(0, 4))],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(color: Colors.orange.shade50, shape: BoxShape.circle),
                child: Icon(Icons.auto_awesome, color: Colors.orange.shade700, size: 18),
              ),
              const SizedBox(width: 12),
              Text("Master $skill", style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
            ],
          ),
          const SizedBox(height: 12),
          if (course != null)
             _buildResourceLink(Icons.school_outlined, course['name'], course['url'], Colors.blue),
          if (youtube != null)
             _buildResourceLink(Icons.play_circle_outline, youtube['title'], youtube['url'], Colors.red),
        ],
      ),
    );
  }

  Widget _buildResourceLink(IconData icon, String title, String url, Color color) {
    return Padding(
      padding: const EdgeInsets.only(top: 8.0),
      child: InkWell(
        onTap: () => launchUrl(Uri.parse(url)),
        borderRadius: BorderRadius.circular(8),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: color.withOpacity(0.05),
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: color.withOpacity(0.1)),
          ),
          child: Row(
            children: [
              Icon(icon, size: 16, color: color),
              const SizedBox(width: 8),
              Expanded(child: Text(title, style: TextStyle(fontSize: 12, color: color, fontWeight: FontWeight.w500), overflow: TextOverflow.ellipsis)),
              Icon(Icons.open_in_new, size: 12, color: color),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildTipsSection() {
    final List tips = currentResult['tips'] is List ? currentResult['tips'] : [];
    if (tips.isEmpty) return const SizedBox.shrink();
    
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("Growth & Improvement", style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.blueGrey)),
        const SizedBox(height: 12),
        ... tips.map((tip) => Card(
          elevation: 0,
          margin: const EdgeInsets.only(bottom: 8),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12), side: BorderSide(color: Colors.blueGrey.shade100)),
          color: Colors.white,
          child: Padding(
            padding: const EdgeInsets.all(12.0),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(Icons.lightbulb_outline, size: 20, color: Colors.amber),
                const SizedBox(width: 12),
                Expanded(child: Text(tip, style: const TextStyle(fontSize: 14))),
              ],
            ),
          ),
        )).toList(),
      ],
    );
  }

  Widget _buildInterviewSection() {
    final Map<String, dynamic> prep = currentResult['interview_prep'] is Map
        ? Map<String, dynamic>.from(currentResult['interview_prep'])
        : {"technical": [], "projects": [], "scenarios": [], "hr": [], "revision": []};

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(Icons.psychology_alt, color: Colors.orange.shade800),
            const SizedBox(width: 8),
            Text("Pro Interview Strategy", style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.orange.shade900)),
          ],
        ),
        const SizedBox(height: 16),
        
        // 1. TOP TECHNICAL QUESTIONS
        if (prep['technical'] is List && (prep['technical'] as List).isNotEmpty) ...[
          _buildCategoryHeader("TOP TECHNICAL QUESTIONS", Icons.code),
          _buildListPrepCategory(prep['technical'] as List, Colors.orange.shade50, Icons.code),
          const SizedBox(height: 20),
        ],

        // 2. PROJECT-BASED QUESTIONS
        if (prep['projects'] is List && (prep['projects'] as List).isNotEmpty) ...[
          _buildCategoryHeader("PROJECT-BASED QUESTIONS", Icons.assignment_outlined),
          _buildListPrepCategory(prep['projects'] as List, Colors.blue.shade50, Icons.folder_special),
          const SizedBox(height: 20),
        ],

        // 3. SCENARIO / PROBLEM QUESTIONS
        if (prep['scenarios'] is List && (prep['scenarios'] as List).isNotEmpty) ...[
          _buildCategoryHeader("SCENARIO / PROBLEM QUESTIONS", Icons.troubleshoot),
          _buildListPrepCategory(prep['scenarios'] as List, Colors.purple.shade50, Icons.bolt),
          const SizedBox(height: 20),
        ],

        // 4. HR / BEHAVIORAL QUESTIONS
        if (prep['hr'] is List && (prep['hr'] as List).isNotEmpty) ...[
          _buildCategoryHeader("HR / BEHAVIORAL QUESTIONS", Icons.people_outline),
          _buildListPrepCategory(prep['hr'] as List, Colors.teal.shade50, Icons.chat_bubble_outline),
          const SizedBox(height: 20),
        ],

        // 5. RAPID REVISION LIST
        if (prep['revision'] is List && (prep['revision'] as List).isNotEmpty) ...[
          _buildCategoryHeader("RAPID REVISION LIST", Icons.bolt),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: (prep['revision'] as List).map((topic) => Chip(
              label: Text(topic.toString().toUpperCase(), style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
              backgroundColor: Colors.amber.shade100,
              side: BorderSide(color: Colors.amber.shade300),
            )).toList(),
          ),
        ],

        const SizedBox(height: 30),
        
        // GENERATE MORE BUTTON
        Center(
          child: Column(
            children: [
              if (_isGeneratingMore)
                const CircularProgressIndicator()
              else
                ElevatedButton.icon(
                  onPressed: _generateMoreQuestions,
                  icon: const Icon(Icons.auto_awesome),
                  label: const Text("Generate More Questions"),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.indigo,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                  ),
                ),
              const SizedBox(height: 10),
              Text(
                "Fetch more targeted questions from your projects",
                style: TextStyle(fontSize: 12, color: Colors.grey[600]),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildCategoryHeader(String title, IconData icon) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        children: [
          Icon(icon, size: 16, color: Colors.grey[700]),
          const SizedBox(width: 6),
          Text(title, style: TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: Colors.grey[700], letterSpacing: 1.1)),
        ],
      ),
    );
  }

  Widget _buildTechQuestionCard(Map<String, dynamic> q) {
    return Card(
      elevation: 0,
      margin: const EdgeInsets.only(bottom: 12),
      color: Colors.white,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16), side: BorderSide(color: Colors.orange.shade100)),
      child: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(q['question'], style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15, color: Colors.black87)),
            const Divider(height: 20),
            _buildPrepDetail("Why interviewer asks:", q['why'], Icons.help_outline),
            const SizedBox(height: 12),
            _buildPrepDetail("Suggested Answer:", q['answer'], Icons.forum_outlined, isBold: true),
            const SizedBox(height: 12),
            _buildPrepDetail("Mistakes to avoid:", q['mistakes'], Icons.warning_amber_rounded, color: Colors.red.shade700),
          ],
        ),
      ),
    );
  }

  Widget _buildEngineStatusSection() {
    final engines = widget.engines!;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      decoration: BoxDecoration(
        color: Colors.indigo.shade50.withOpacity(0.5),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.indigo.shade100),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.hub_outlined, size: 14, color: Colors.indigo.shade700),
              const SizedBox(width: 8),
              Text("AI ENGINE STATUS", 
                style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, letterSpacing: 0.5, color: Colors.indigo.shade700)),
            ],
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 12,
            runSpacing: 8,
            children: [
              _buildEngineMiniTag("Matching", engines['cross_encoder'] ?? "Unknown"),
              _buildEngineMiniTag("Q-Gen", engines['qg_model'] ?? "Unknown"),
              _buildEngineMiniTag("Insights", engines['gemini'] == "Active" ? "Gemini 1.5" : "Local Logic"),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildEngineMiniTag(String label, String value) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text("$label: ", style: const TextStyle(fontSize: 10, color: Colors.grey, fontWeight: FontWeight.w500)),
        Text(value, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Colors.indigo)),
      ],
    );
  }

  Widget _buildHRQuestionCard(Map<String, dynamic> q) {
    return Card(
      elevation: 0,
      margin: const EdgeInsets.only(bottom: 8),
      color: Colors.grey[50],
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      child: Padding(
        padding: const EdgeInsets.all(12.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text("Q: ${q['question']}", style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
            const SizedBox(height: 8),
            Text("Strategy: ${q['approach']}", style: const TextStyle(fontSize: 13, fontStyle: FontStyle.italic, color: Colors.black54)),
          ],
        ),
      ),
    );
  }

  Widget _buildListPrepCategory(List items, Color bgColor, IconData icon) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: bgColor, borderRadius: BorderRadius.circular(16)),
      child: Column(
        children: items.map((item) {
          // Robustly handle both simple Strings and legacy Map objects
          String text = "";
          if (item is String) {
            text = item;
          } else if (item is Map) {
            text = item['question'] ?? item['approach'] ?? item.toString();
          } else {
            text = item.toString();
          }

          return Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(icon, size: 16, color: Colors.blueGrey),
                const SizedBox(width: 8),
                Expanded(child: Text(text, style: const TextStyle(fontSize: 14, height: 1.4))),
              ],
            ),
          );
        }).toList(),
      ),
    );
  }

  Widget _buildPrepDetail(String label, String content, IconData icon, {bool isBold = false, Color? color}) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 16, color: color ?? Colors.blueGrey),
        const SizedBox(width: 8),
        Expanded(
          child: RichText(
            text: TextSpan(
              style: TextStyle(fontSize: 13, height: 1.4, color: color ?? Colors.black87),
              children: [
                TextSpan(text: "$label ", style: const TextStyle(fontWeight: FontWeight.bold)),
                TextSpan(text: content, style: TextStyle(fontWeight: isBold ? FontWeight.bold : FontWeight.normal, color: isBold ? Colors.indigo.shade800 : null)),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

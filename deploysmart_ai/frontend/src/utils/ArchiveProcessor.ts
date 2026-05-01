import JSZip from 'jszip';
import Papa from 'papaparse';

export interface ExtractedData {
  profile: any;
  positions: any[];
  education: any[];
  skills: any[];
  connections: any[];
  certifications: any[];
  projects: any[];
  languages: any[];
  recommendations: any[];
  summary_stats: {
    roles_count: number;
    skills_count: number;
    connection_count: number;
  };
}

export const processLinkedInArchive = async (file: File, onProgress: (msg: string) => void): Promise<ExtractedData> => {
  const zip = new JSZip();
  const contents = await zip.loadAsync(file);
  
  const data: ExtractedData = { 
    profile: {}, 
    positions: [], 
    education: [], 
    skills: [], 
    connections: [], 
    certifications: [], 
    projects: [], 
    languages: [], 
    recommendations: [],
    summary_stats: { roles_count: 0, skills_count: 0, connection_count: 0 }
  };

  // Helper: Find file even if inside a subfolder
  const readCsv = async (filename: string) => {
    let fileRef = contents.file(filename);
    
    // Fallback: Recursive search if root match fails
    if (!fileRef) {
        const foundPath = Object.keys(contents.files).find(path => path.toLowerCase().endsWith(filename.toLowerCase()));
        if (foundPath) fileRef = contents.file(foundPath);
    }

    if (!fileRef) return [];
    
    const text = await fileRef.async('string');
    return new Promise<any[]>((resolve) => {
      Papa.parse(text, {
        header: true,
        skipEmptyLines: true,
        complete: (results) => resolve(results.data),
        error: () => resolve([])
      });
    });
  };

  try {
    onProgress("Decrypting Archive Structure...");

    // 1. IDENTITY
    onProgress("Synthesizing Identity Layer (Profile.csv)...");
    const profile = await readCsv('Profile.csv');
    if (profile.length) data.profile = profile[0];

    // 2. CAREER VECTOR
    onProgress("Extracting Temporal Career Nodes (Positions.csv)...");
    data.positions = await readCsv('Positions.csv');

    // 3. KNOWLEDGE GRAPH
    onProgress("Mapping Knowledge Base (Education, Certifications)...");
    data.education = await readCsv('Education.csv');
    data.certifications = await readCsv('Certifications.csv');

    // 4. COMPETENCY MATRIX
    onProgress("Vectorizing Skill Clusters (Skills.csv)...");
    data.skills = await readCsv('Skills.csv');
    data.languages = await readCsv('Languages.csv');

    // 5. SOCIAL GRAPH
    onProgress("Constructing Network Topology (Connections, Recommendations)...");
    data.connections = await readCsv('Connections.csv');
    data.recommendations = await readCsv('Recommendations_Received.csv');

    // 6. ARTIFACTS
    onProgress("Analyzing Output Artifacts (Projects.csv)...");
    data.projects = await readCsv('Projects.csv');

    // Stats Calculation
    data.summary_stats = {
        roles_count: data.positions.length,
        skills_count: data.skills.length,
        connection_count: data.connections.length
    };

    onProgress("Ingestion Complete. Neural Profile Active.");
    return data;

  } catch (err) {
    console.error("Extraction Failed", err);
    throw new Error("Failed to parse archive. Ensure it is a valid LinkedIn export.");
  }
};
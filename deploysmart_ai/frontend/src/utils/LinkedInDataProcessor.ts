import JSZip from 'jszip';
import Papa from 'papaparse';

/**
 * Utility to parse LinkedIn Data Archive (ZIP)
 * Extracts and processes Positions.csv, Skills.csv, and Profile.csv.
 */

export interface LinkedInProfileData {
  fullName: string;
  headline: string;
  industry: string;
  positions: { title: string; company: string; startDate: string; endDate: string; description: string }[];
  skills: string[];
}

export const processLinkedInArchive = async (file: File): Promise<LinkedInProfileData> => {
  return new Promise(async (resolve, reject) => {
    try {
      console.log("[LinkedInProcessor] Processing ZIP archive:", file.name);
      const zip = new JSZip();
      const content = await zip.loadAsync(file);
      
      let profileData = { fullName: "Guest User", headline: "Professional", industry: "General" };
      let positions: any[] = [];
      let skills: string[] = [];

      // Helper to find file case-insensitively
      const findFile = (name: string) => Object.keys(content.files).find(key => key.toLowerCase().endsWith(name.toLowerCase()));

      // 1. Parse Profile.csv
      const profileKey = findFile('Profile.csv');
      if (profileKey) {
        const text = await content.files[profileKey].async('text');
        const parsed = Papa.parse(text, { header: true, skipEmptyLines: true });
        if (parsed.data.length > 0) {
           const p: any = parsed.data[0];
           profileData = {
             fullName: `${p['First Name'] || ''} ${p['Last Name'] || ''}`.trim(),
             headline: p['Headline'] || "",
             industry: p['Industry'] || "General"
           };
        }
      }

      // 2. Parse Positions.csv
      const posKey = findFile('Positions.csv');
      if (posKey) {
        const text = await content.files[posKey].async('text');
        const parsed = Papa.parse(text, { header: true, skipEmptyLines: true });
        positions = parsed.data.map((row: any) => ({
          title: row['Title'] || 'Unknown Role',
          company: row['Company Name'] || 'Unknown Company',
          startDate: row['Started On'] || '',
          endDate: row['Finished On'] || 'Present',
          description: row['Description'] || ""
        }));
      }

      // 3. Parse Skills.csv
      const skillsKey = findFile('Skills.csv');
      if (skillsKey) {
        const text = await content.files[skillsKey].async('text');
        const parsed = Papa.parse(text, { header: true, skipEmptyLines: true });
        skills = parsed.data.map((row: any) => row['Name']);
      }

      // 4. Construct Final Object
      const finalData: LinkedInProfileData = {
        ...profileData,
        positions,
        skills
      };

      console.log("[LinkedInProcessor] Extraction Complete:", finalData);
      resolve(finalData);

    } catch (error) {
      console.error("[LinkedInProcessor] Failed to parse Archive:", error);
      reject(error);
    }
  });
};

// Fallback for direct CSV upload list if ZIP fails or user selects multiple files
export const processLinkedInFiles = async (files: FileList): Promise<LinkedInProfileData> => {
    // Implementation for direct file list parsing if needed (reuse logic above)
    return { fullName: "", headline: "", industry: "", positions: [], skills: [] }; 
};
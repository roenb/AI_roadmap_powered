import React, { useState } from 'react';
import { Box, Button, VStack, Heading, FormControl, FormLabel, Select, Input, HStack, useToast, Text } from '@chakra-ui/react';

// [FIX] Explicit Interfaces to satisfy TypeScript Build
export interface WizardData {
  companySize: string;
  industry: string;
  email?: string;
}

interface ReadinessWizardProps {
  onSubmit: (data: WizardData) => void;
}

export default function ReadinessWizard({ onSubmit }: ReadinessWizardProps) {
  const [step, setStep] = useState(0);
  const [companySize, setCompanySize] = useState("");
  const [industry, setIndustry] = useState("");
  const [email, setEmail] = useState("");
  const toast = useToast();

  const handleNext = () => {
    if (step === 0 && !companySize) {
      toast({ title: "Please select a company size", status: "warning", position: "top" });
      return;
    }
    if (step === 1 && !industry) {
      toast({ title: "Please select an industry", status: "warning", position: "top" });
      return;
    }
    setStep(prev => prev + 1);
  };

  const handleSubmit = () => {
    onSubmit({ companySize, industry, email });
  };

  return (
    <Box p={6} bg="whiteAlpha.100" borderRadius="xl" border="1px solid" borderColor="whiteAlpha.200">
      <VStack spacing={6} align="stretch">
        <Heading size="md" color="white">
          {step === 0 && "Organization Scale"}
          {step === 1 && "Industry Vertical"}
          {step === 2 && "Finalize Analysis"}
        </Heading>

        {step === 0 && (
          <FormControl>
            <FormLabel color="gray.300">Company Size</FormLabel>
            <Select 
              value={companySize} 
              onChange={(e) => setCompanySize(e.target.value)} 
              placeholder="Select size"
              color="white"
              bg="blackAlpha.500"
              borderColor="whiteAlpha.300"
            >
              <option value="startup" style={{ color: 'black' }}>Startup (1-50)</option>
              <option value="sme" style={{ color: 'black' }}>SME (51-500)</option>
              <option value="enterprise" style={{ color: 'black' }}>Enterprise (500+)</option>
            </Select>
          </FormControl>
        )}

        {step === 1 && (
          <FormControl>
            <FormLabel color="gray.300">Industry</FormLabel>
            <Select 
              value={industry} 
              onChange={(e) => setIndustry(e.target.value)} 
              placeholder="Select industry"
              color="white"
              bg="blackAlpha.500"
              borderColor="whiteAlpha.300"
            >
              <option value="tech" style={{ color: 'black' }}>Technology</option>
              <option value="finance" style={{ color: 'black' }}>Finance</option>
              <option value="healthcare" style={{ color: 'black' }}>Healthcare</option>
              <option value="manufacturing" style={{ color: 'black' }}>Manufacturing</option>
            </Select>
          </FormControl>
        )}

        {step === 2 && (
          <VStack spacing={4}>
            <Text color="gray.400" fontSize="sm">
              Ready to generate your impact forecast based on {companySize.toUpperCase()} scale in {industry.toUpperCase()}.
            </Text>
            <FormControl>
              <FormLabel color="gray.300">Email Report (Optional)</FormLabel>
              <Input 
                value={email} 
                onChange={(e) => setEmail(e.target.value)} 
                placeholder="user@company.com"
                color="white"
                borderColor="whiteAlpha.300"
              />
            </FormControl>
          </VStack>
        )}

        <HStack justify="space-between" mt={4}>
          <Button 
            variant="ghost" 
            isDisabled={step === 0} 
            onClick={() => setStep(s => s - 1)}
            color="gray.400"
            _hover={{ color: "white", bg: "whiteAlpha.200" }}
          >
            Back
          </Button>
          
          {step < 2 ? (
            <Button colorScheme="cyan" onClick={handleNext}>Next</Button>
          ) : (
            <Button colorScheme="green" onClick={handleSubmit} boxShadow="0 0 15px rgba(72, 187, 120, 0.4)">Run Simulation</Button>
          )}
        </HStack>
      </VStack>
    </Box>
  );
}
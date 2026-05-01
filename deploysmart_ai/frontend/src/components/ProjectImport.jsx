import { Box, Heading, VStack, Button, Text } from "@chakra-ui/react";
import { useEffect, useState } from "react";
import { fetchLocalProjects } from "@/services/projectRuleService";
import { useRouter } from "next/router";

export default function ProjectImport() {
  const [projects, setProjects] = useState([]);
  const router = useRouter();

  useEffect(() => {
    fetchLocalProjects().then(setProjects);
  }, []);

  return (
    <Box p={8} maxW="6xl" mx="auto">
      <Heading size="lg" mb={4}>
        Import Existing Project
      </Heading>
      <VStack align="stretch" spacing={4}>
        {projects.length === 0 && (
          <Text color="gray.500">No locally saved projects found.</Text>
        )}
        {projects.map((project) => (
          <Box key={project.id} p={4} borderWidth={1} borderRadius="md">
            <Heading size="sm">{project.name}</Heading>
            <Text fontSize="sm" color="gray.600">
              Last updated: {project.updatedAt}
            </Text>
            <Button
              mt={2}
              size="sm"
              onClick={() =>
                router.push(`/project-configuration?id=${project.id}`)
              }
            >
              Load
            </Button>
          </Box>
        ))}
      </VStack>
    </Box>
  );
}

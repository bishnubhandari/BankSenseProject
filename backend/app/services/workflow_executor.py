import json
import re
from sqlalchemy.orm import Session
from app.models_agentic import ToolSession, AgentWorkflow, BankTool, AITool

class WorkflowExecutor:
    def __init__(self, db: Session):
        self.db = db

    def start_workflow(self, session_id: str, workflow_id: int):
        """Initialize a new workflow session"""
        workflow = self.db.query(AgentWorkflow).filter(AgentWorkflow.id == workflow_id).first()
        if not workflow:
            return None
        
        # Create a new session tracking state
        # storage format: {"step_index": 0, "answers": {}, "workflow_id": 123}
        initial_data = {
            "workflow_id": workflow.id, 
            "step_index": 0, 
            "step_index": 0, 
            "answers": {},
            "retries": 0
        }
        
        # Find first step message
        try:
            steps = json.loads(workflow.steps)
        except:
            return "Error: Workflow definition is invalid."
            
        first_step = steps[0]
        
        # Save session
        tool_session = ToolSession(
            session_id=session_id,
            tool_name=f"workflow:{workflow.id}", # Virtual tool name
            state="running",
            data=json.dumps(initial_data)
        )
        self.db.add(tool_session)
        self.db.commit()
        
        initial_msg = workflow.initial_message or f"**Starting {workflow.name}...**"
        
        return f"{initial_msg}\n\n" + self.format_step_message(first_step, 0, len(steps))

    async def process_step(self, session_id: str, user_input: str, session: ToolSession):
        """Process user input for current step and move to next"""
        data = json.loads(session.data)

        # SPECIAL STATE: Awaiting Tool OTP
        if session.state == "awaiting_tool_otp":
            return await self._handle_otp_verification(session, user_input, data)
        
        # SPECIAL STATE: Awaiting Retry
        if session.state == "awaiting_retry":
             input_lower = user_input.lower()
             
             if input_lower in ['yes', 'y', 'restart']:
                 # RESTART LOGIC
                 # Reset session data
                 data['step_index'] = 0
                 data['answers'] = {}
                 data['retries'] = 0
                 # Don't clear 'workflow_id'
                 
                 # Save state
                 session.state = "running"
                 session.data = json.dumps(data)
                 self.db.commit()
                 
                 # Return Step 1
                 workflow_id = data['workflow_id']
                 workflow = self.db.query(AgentWorkflow).filter(AgentWorkflow.id == workflow_id).first()
                 steps = json.loads(workflow.steps)
                 first_step = steps[0]
                 
                 return {"response": self.format_step_message(first_step, 0, len(steps)), "status": "continue"}
                 
             elif input_lower in ['no', 'n', 'cancel']:
                 # Cancel and Show Menu
                 session.state = "cancelled"
                 self.db.commit()
                 
                 # Get Menu (Simple reconstruction or call MenuService if easy)
                 # Since we don't want to import MenuService inside methods if possible, let's just return a generic msg
                 # The user says "show the initial menu options".
                 # We can construct it via MenuService
                 from app.services.menu_service import MenuService
                 menu_service = MenuService(self.db)
                 
                 # We need bank_id. Workflow has it.
                 workflow_id = data['workflow_id']
                 workflow = self.db.query(AgentWorkflow).filter(AgentWorkflow.id == workflow_id).first()
                 
                 config = menu_service.get_config(workflow.bank_id)
                 menu = menu_service.get_bank_menu(workflow.bank_id)
                 
                 menu_text = "Okay, let's start over.\n\n📋 **Quick Menu:**\n"
                 for item in menu:
                     menu_text += f"\n• {item['title']}"
                     if item['children']:
                         for child in item['children']:
                             menu_text += f"\n  - {child['title']}"
                 
                 return {"response": menu_text, "status": "completed"}
             else:
                 return {"response": "Please answer **Yes** to restart or **No** to return to menu.", "status": "continue"}

        workflow_id = data['workflow_id']
        step_index = data['step_index']
        answers = data['answers']
        
        workflow = self.db.query(AgentWorkflow).filter(AgentWorkflow.id == workflow_id).first()
        if not workflow:
            return {"response": "Error: Workflow not found.", "status": "error"}
            
        steps = json.loads(workflow.steps)
        current_step = steps[step_index]
        
        # 1. Validate Input
        validation_error = self.validate_input(user_input, current_step)
        
        if user_input.lower() in ['exit', 'quit', 'cancel']:
             session.state = "cancelled"
             self.db.commit()
             return {"response": "❌ Workflow cancelled.", "status": "completed"}
             
        if validation_error:
            # Increment Retry Count
            retries = data.get('retries', 0) + 1
            if retries >= 3:
                # Terminate Session
                session.state = "failed"
                self.db.commit()
                failure_msg = workflow.failure_message or f"⚠️ **Oops!**\n\nIt seems we're having trouble understanding the input. Let's take a break.\n\nWould you like to start again?"
                return {
                    "response": failure_msg, 
                    "status": "completed"
                }
            
            # Save Retries
            data['retries'] = retries
            session.data = json.dumps(data)
            self.db.commit()
            
            return {"response": f"{validation_error}\n\n{current_step['label']}", "status": "continue"}
            
        data['retries'] = 0
            
        # 2. Store Answer
        answers[current_step['id']] = user_input
        
        # 3. Advance Step
        next_index = step_index + 1
        
        # Check if done
        if next_index >= len(steps):
             # Save answers first
            data['answers'] = answers
            session.data = json.dumps(data)
            self.db.commit()

            # Execute Final Tool (This will handle Verification -> OTP -> Final Logic)
            final_response = await self.execute_final_tool(workflow.final_tool, answers, workflow=workflow, session=session)
            
            # Use 'completed' only if tool really finished. 
            # execute_final_tool might change state to 'awaiting_tool_otp' and return "Enter OTP"
            # check session state again
            self.db.refresh(session)
            status = "completed" if session.state == "completed" else "continue"
            
            return {"response": final_response, "status": status}
        
        # Move to next step (Legacy trigger_tool logic removed as per new requirement)
        data['step_index'] = next_index
        data['answers'] = answers
        session.data = json.dumps(data)
        self.db.commit()
        
        next_step = steps[next_index]
        return {
            "response": self.format_step_message(next_step, next_index, len(steps)), 
            "status": "continue"
        }

    async def _handle_otp_verification(self, session: ToolSession, otp_input: str, data: dict):
        """Handle OTP input when in awaiting_tool_otp state"""
        workflow_id = data.get('workflow_id')
        workflow = self.db.query(AgentWorkflow).filter(AgentWorkflow.id == workflow_id).first()
        
        # Get Tool Config again
        # We need to know which tool triggered this. 
        # For now assume workflow.final_tool is the one.
        tool_name = workflow.final_tool
        bank_tool = self.db.query(BankTool).join(AITool).filter(
            BankTool.bank_id == workflow.bank_id,
            AITool.name == tool_name
        ).first()

        # 1. Call Verify OTP API
        try:
            # Construct payload
            otp_payload = {}
            # Map account number if possible (using mapped answers)
            # We reuse the logic from _call_external_api_generic to map params? 
            # Or just send 'account_number' and 'otp'?
            # Let's simple-map from answers
            if bank_tool.parameter_mapping:
                mapping = json.loads(bank_tool.parameter_mapping)
                # Reverse lookup or direct? Usually mapping is "api_param": "wf_var"
                # We need "account_number" for the OTP verify api probably.
                for api_param, source_key in mapping.items():
                    if source_key in data['answers']:
                         otp_payload[api_param] = data['answers'][source_key]
            
            otp_payload['otp'] = otp_input # Standard key
            
            # API Call
            await self._call_api_raw(bank_tool.otp_verify_api, otp_payload)
            
            # 2. If Valid, Proceed to Final Tool Execution
            # We pass skip_security=True to bypass verif/otp checks
            final_response = await self.execute_final_tool(tool_name, data['answers'], workflow=workflow, session=session, skip_security=True)
            
            # CRITICAL: Close the session!
            session.state = "completed"
            self.db.commit()
            
            return {"response": final_response, "status": "completed"}

        except Exception as e:
            # OTP Failed
            return {"response": f"❌ **OTP Verification Failed**\n\n{str(e)}\n\nPlease try again.", "status": "continue"}

    def validate_input(self, input_text: str, step: dict):
        if step.get('validation') and step['validation'].get('regex'):
            pattern = step['validation']['regex']
            if not re.match(pattern, input_text):
                return step['validation'].get('error', 'Invalid format. Please try again.')
        return None

    def format_step_message(self, step: dict, index: int, total: int):
        msg = f"**Step {index + 1} of {total}:** {step['label']}"
        if step['type'] == 'dropdown' and step.get('options'):
            msg += "\n\nOptions:\n" + "\n".join([f"- {opt}" for opt in step['options']])
        return msg

    async def execute_final_tool(self, tool_name: str, args: dict, workflow: AgentWorkflow = None, session: ToolSession = None, skip_security: bool = False, use_workflow_success_msg: bool = True):
        success_msg_template = workflow.success_message if (workflow and use_workflow_success_msg) else None
        
        # 1. Lookup Bank Tools Config
        if workflow:
            bank_tool = self.db.query(BankTool).join(AITool).filter(
                BankTool.bank_id == workflow.bank_id,
                AITool.name == tool_name
            ).first()
            
            if bank_tool and bank_tool.is_enabled:
                try:
                    # --- SECURITY PHASE ---
                    if not skip_security:
                        # A. Customer Verification
                        if bank_tool.requires_verification and bank_tool.verification_api:
                             # Map args to verification payload
                             # Reuse generic mapping or expect standard keys?
                             # Let's use the tool's parameter_mapping for consistency
                             await self._call_external_api_generic(
                                 bank_tool, args, 
                                 override_endpoint=bank_tool.verification_api,
                                 return_raw=True # Just check for 200 OK
                             )
                        
                        # B. OTP Generation
                        if bank_tool.requires_otp and bank_tool.otp_gen_api:
                            # Call Generate OTP
                            otp_resp = await self._call_external_api_generic(
                                bank_tool, args,
                                override_endpoint=bank_tool.otp_gen_api,
                                return_raw=True
                            )
                            
                            # Parse debug otp if available
                            debug_msg = ""
                            if 'debug_otp' in otp_resp:
                                debug_msg = f"\n\n(Dev Note: OTP is **{otp_resp['debug_otp']}**)"
                            
                            # Update Session State
                            if session:
                                session.state = "awaiting_tool_otp"
                                self.db.commit()
                            
                            return f"🔒 **Security Verification**\n\nWe have sent a 6-digit OTP to your registered {bank_tool.otp_channel}. Please enter it below.{debug_msg}"

                    # After OTP logic
                    # We are here if skipping security OR we just passed it in this very call (wait, no)
                    # Actually, if we pass Config Verification, we proceed locally.
                    # If we pass OTP Gen, we return early.
                    # If we are effectively AT the Final Execution Phase, it means Security is Clear.
                    if session:
                        # Mark security as verified for future retries
                        data = json.loads(session.data)
                        data['security_verified'] = True
                        # Persist
                        session.data = json.dumps(data)
                        self.db.commit()

                    # --- FINAL EXECUTION PHASE ---
                    if bank_tool.api_endpoint:
                         return await self._call_external_api_generic(bank_tool, args, success_template=success_msg_template)
                         
                except Exception as e:
                    # Update session to Retry State
                    if session:
                        session.state = "awaiting_retry"
                        self.db.commit()
                    return f"⚠️ **System Error:** Failed to execute tool.\n\nError: {str(e)}\n\n**Would you like to start over?**\n- **Yes:** Restart the process\n- **No:** Return to main menu"

        # Legacy & Mock Fallback ... (unchanged)
        return f"✅ **Success!** (Mock)"

    async def _call_api_raw(self, url: str, json_data: dict):
        import httpx
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, json=json_data)
            if resp.status_code != 200:
                try:
                    err = resp.json().get('detail', resp.text)
                except: err = resp.text
                raise Exception(err)
            return resp.json()

    async def _call_external_api_generic(self, bank_tool: BankTool, args: dict, success_template: str = None, override_endpoint: str = None, return_raw: bool = False):
        import httpx
        
        # 1. Map Parameters
        params = {}
        if bank_tool.parameter_mapping:
            try:
                mapping = json.loads(bank_tool.parameter_mapping)
                for api_param, source_key in mapping.items():
                    if source_key in args:
                         params[api_param] = args[source_key]
                    else:
                        params[api_param] = ""
            except:
                params = args
        else:
            params = args

        endpoint = override_endpoint if override_endpoint else bank_tool.api_endpoint
        headers = {"Content-Type": "application/json"}
        if bank_tool.api_headers:
            try: headers.update(json.loads(bank_tool.api_headers))
            except: pass

        async with httpx.AsyncClient(timeout=15.0) as client:
            # Assume POST for security calls
            method = "POST" if override_endpoint else bank_tool.api_method
            
            if method == "GET":
                resp = await client.get(endpoint, params=params, headers=headers)
            else:
                resp = await client.post(endpoint, json=params, headers=headers)
            
            if resp.status_code == 200:
                data = resp.json()
                if return_raw: return data
                
                if success_template: return success_template.format(**data) # Allow formatting in success msg too
                elif bank_tool.response_mapping:
                    try: return bank_tool.response_mapping.format(**data)
                    except: return f"✅ **Success**\n\n{json.dumps(data)}"
                else:
                    return f"✅ **Success**\n\n{data.get('message', 'Request processed.')}"
            else:
                try: err_msg = resp.json().get('detail') or resp.text
                except: err_msg = resp.text
                raise Exception(err_msg)

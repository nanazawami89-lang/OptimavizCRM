import requests

API_URL = "http://localhost:8001/api"

# Default email sequences for each brand
sequences = [
    # TaskGo - Onboarding sequence for "Not on Platform" leads
    {
        "brand_id": "taskgo",
        "brand_name": "TaskGo",
        "name": "TaskGo - New Lead Onboarding",
        "description": "4-email sequence to convert leads who haven't signed up to the platform",
        "trigger_stage": "Not on Platform",
        "active": True,
        "steps": [
            {
                "step_number": 1,
                "name": "Welcome / Intro Email",
                "subject": "Welcome to TaskGo, {{name}}! 👋",
                "html_content": "<!DOCTYPE html><html><body style=\"font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;\"><div style=\"background: linear-gradient(135deg, #F5A623, #E89614); color: white; padding: 30px; border-radius: 12px; text-align: center;\"><h1 style=\"margin: 0;\">Welcome to TaskGo!</h1></div><p>Hi {{name}},</p><p>Thanks for your interest in TaskGo - Australia's leading platform for connecting service providers with clients!</p><p>We help thousands of professionals like you find consistent work opportunities in cleaning, aged care, disability support, and more.</p><p><a href=\"#\" style=\"background: #F5A623; color: white; padding: 12px 24px; text-decoration: none; border-radius: 8px; display: inline-block; margin: 10px 0;\">Sign Up Now</a></p><p>Have questions? Just reply to this email - we're here to help!</p><p>Best regards,<br>The TaskGo Team</p></body></html>",
                "delay_days": 0
            },
            {
                "step_number": 2,
                "name": "Follow-up #1 - Benefits",
                "subject": "{{name}}, here's why service pros choose TaskGo",
                "html_content": "<!DOCTYPE html><html><body style=\"font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;\"><h2>Hi {{name}},</h2><p>Just checking in! Here's why thousands of professionals are joining TaskGo:</p><ul style=\"line-height: 1.8;\"><li>✓ <strong>Steady Work Flow</strong> - Connect with new clients daily</li><li>✓ <strong>Set Your Own Rates</strong> - You're in control</li><li>✓ <strong>Easy to Use</strong> - Simple app, no tech skills needed</li><li>✓ <strong>Get Paid Fast</strong> - Quick, secure payments</li></ul><p><a href=\"#\" style=\"background: #F5A623; color: white; padding: 12px 24px; text-decoration: none; border-radius: 8px; display: inline-block;\">Join TaskGo Today</a></p><p>Best,<br>TaskGo Team</p></body></html>",
                "delay_days": 3
            },
            {
                "step_number": 3,
                "name": "Follow-up #2 - Social Proof",
                "subject": "See what TaskGo pros are earning",
                "html_content": "<!DOCTYPE html><html><body style=\"font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;\"><h2>Hi {{name}},</h2><p>Real stories from real TaskGo pros:</p><blockquote style=\"background: #f9f9f9; padding: 20px; border-left: 4px solid #F5A623; margin: 20px 0;\"><p>\"I've been on TaskGo for 6 months and now I have a full schedule every week!\"</p><strong>- Sarah M., Cleaning Pro</strong></blockquote><blockquote style=\"background: #f9f9f9; padding: 20px; border-left: 4px solid #F5A623; margin: 20px 0;\"><p>\"Finally, a platform that respects service workers. Made $4,500 last month!\"</p><strong>- John D., Personal Support</strong></blockquote><p>Ready to write your own success story?</p><p><a href=\"#\" style=\"background: #F5A623; color: white; padding: 12px 24px; text-decoration: none; border-radius: 8px; display: inline-block;\">Get Started</a></p></body></html>",
                "delay_days": 7
            },
            {
                "step_number": 4,
                "name": "Final Nudge",
                "subject": "Last chance: Special TaskGo offer for {{name}}",
                "html_content": "<!DOCTYPE html><html><body style=\"font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;\"><h2>{{name}}, this is our last email</h2><p>We don't want to overwhelm your inbox, so this is the final email in our welcome series.</p><p><strong>Special offer just for you:</strong> Sign up this week and get <strong>FREE premium listing for 30 days</strong> (worth $99).</p><p><a href=\"#\" style=\"background: #F5A623; color: white; padding: 14px 28px; text-decoration: none; border-radius: 8px; display: inline-block; font-size: 16px; font-weight: bold;\">Claim My Offer</a></p><p>If TaskGo isn't right for you, no hard feelings. We won't email you again about this.</p><p>Wishing you all the best,<br>The TaskGo Team</p></body></html>",
                "delay_days": 14
            }
        ]
    },
    # IDAO - Training engagement
    {
        "brand_id": "idao",
        "brand_name": "IDAO",
        "name": "IDAO - Training Welcome Series",
        "description": "Welcome new training registrants and guide them through enrollment",
        "trigger_stage": "Training Registrant",
        "active": True,
        "steps": [
            {
                "step_number": 1,
                "name": "Registration Confirmation",
                "subject": "Welcome to IDAO Training, {{name}}!",
                "html_content": "<!DOCTYPE html><html><body style=\"font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;\"><div style=\"background: #4A6CF7; color: white; padding: 30px; border-radius: 12px; text-align: center;\"><h1>Welcome to IDAO!</h1><p>Industrial Data Analytics Optima</p></div><p>Hi {{name}},</p><p>Thank you for registering for IDAO training. You're about to embark on a journey to master industrial data analytics.</p><p><strong>What's next?</strong></p><ol><li>Review the curriculum</li><li>Complete the pre-training assessment</li><li>Join our community Slack</li></ol><p><a href=\"#\" style=\"background: #4A6CF7; color: white; padding: 12px 24px; text-decoration: none; border-radius: 8px; display: inline-block;\">Access Training Portal</a></p></body></html>",
                "delay_days": 0
            },
            {
                "step_number": 2,
                "name": "Course Overview",
                "subject": "Your IDAO learning path",
                "html_content": "<!DOCTYPE html><html><body style=\"font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;\"><h2>Hi {{name}},</h2><p>Here's what you'll master in IDAO training:</p><ul style=\"line-height: 1.8;\"><li>📊 Industrial data collection methods</li><li>🔍 Advanced analytics techniques</li><li>📈 Predictive modeling</li><li>⚡ Real-time monitoring systems</li><li>🛠️ Industry-leading tools</li></ul><p>Ready to dive in?</p><p><a href=\"#\" style=\"background: #4A6CF7; color: white; padding: 12px 24px; text-decoration: none; border-radius: 8px; display: inline-block;\">Start Learning</a></p></body></html>",
                "delay_days": 2
            }
        ]
    },
    # OptimaClean - Job seeker engagement
    {
        "brand_id": "optimaclean",
        "brand_name": "OptimaClean",
        "name": "OptimaClean - Job Seeker Onboarding",
        "description": "Engage job seekers looking for cleaning work",
        "trigger_stage": "Job Seeker",
        "active": True,
        "steps": [
            {
                "step_number": 1,
                "name": "Application Received",
                "subject": "Application received - OptimaClean",
                "html_content": "<!DOCTYPE html><html><body style=\"font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;\"><div style=\"background: #3BA3F5; color: white; padding: 30px; border-radius: 12px; text-align: center;\"><h1>OptimaClean</h1><p>Application Confirmation</p></div><p>Hi {{name}},</p><p>Thanks for applying to join the OptimaClean team! We've received your application and our team will review it shortly.</p><p><strong>Next steps:</strong></p><ol><li>Application review (1-2 business days)</li><li>Phone interview</li><li>Trial cleaning session</li><li>Onboarding</li></ol><p>We'll be in touch soon!</p></body></html>",
                "delay_days": 0
            },
            {
                "step_number": 2,
                "name": "Application Tips",
                "subject": "While you wait: Tips for your interview",
                "html_content": "<!DOCTYPE html><html><body style=\"font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;\"><h2>Hi {{name}},</h2><p>While we review your application, here are some tips to prepare for your interview:</p><ul style=\"line-height: 1.8;\"><li>💪 Highlight your reliability and attention to detail</li><li>🎯 Be ready to discuss your availability</li><li>📋 Have your references ready</li><li>🌟 Share what makes you a great team member</li></ul><p>We can't wait to chat with you!</p></body></html>",
                "delay_days": 3
            }
        ]
    },
    # NestWise - Host onboarding
    {
        "brand_id": "nestwise",
        "brand_name": "NestWise",
        "name": "NestWise - New Host Welcome",
        "description": "Welcome new Airbnb hosts and guide them through onboarding",
        "trigger_stage": "Onboarding",
        "active": True,
        "steps": [
            {
                "step_number": 1,
                "name": "Welcome Host",
                "subject": "Welcome to NestWise, {{name}}! 🏡",
                "html_content": "<!DOCTYPE html><html><body style=\"font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;\"><div style=\"background: #D4A843; color: white; padding: 30px; border-radius: 12px; text-align: center;\"><h1>Welcome to NestWise!</h1><p>Premium Airbnb Property Management</p></div><p>Hi {{name}},</p><p>Welcome aboard! We're thrilled to manage your Airbnb property with you.</p><p>NestWise handles everything so you can earn passive income from your property:</p><ul><li>🔑 Guest check-ins/outs</li><li>🧹 Professional cleaning</li><li>📱 24/7 guest support</li><li>📊 Monthly revenue reports</li></ul><p>Your dedicated account manager will reach out within 24 hours.</p></body></html>",
                "delay_days": 0
            },
            {
                "step_number": 2,
                "name": "Property Setup",
                "subject": "Let's optimize your listing",
                "html_content": "<!DOCTYPE html><html><body style=\"font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;\"><h2>Hi {{name}},</h2><p>Now that you're set up, let's maximize your earnings!</p><p>Our team will:</p><ul style=\"line-height: 1.8;\"><li>📸 Schedule professional photography</li><li>✏️ Optimize your listing description</li><li>💰 Set competitive pricing</li><li>⭐ Boost your visibility on Airbnb</li></ul><p>Hosts who follow our process earn an average <strong>40% more</strong> than self-managed listings!</p></body></html>",
                "delay_days": 5
            }
        ]
    }
]

def seed_sequences():
    print("Seeding email sequences...")
    for seq in sequences:
        try:
            response = requests.post(f"{API_URL}/sequences", json=seq)
            if response.status_code == 200:
                print(f"✓ Created sequence: {seq['name']}")
            else:
                print(f"✗ Failed to create {seq['name']}: {response.text}")
        except Exception as e:
            print(f"✗ Error creating {seq['name']}: {str(e)}")

if __name__ == "__main__":
    seed_sequences()
    print("\n✅ Email sequences seeding complete!")
